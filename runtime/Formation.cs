using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using J = System.Text.Json.JsonElement;
using Row = System.Collections.Generic.Dictionary<string, object>;
using static AutoBound.Data;

namespace AutoBound
{
    internal sealed partial class Reports
    {
        internal Row Admit(J i, J r, HashSet<long> removed)
        {
            int wave = i.Int("wave"), paid = 0, followers = 0, dual = 0, overlord = 0;
            long phantom = 0, seraph = 0;
            J[] roster = i.At("roster").Items(), ids = r.At("ids").Items();
            bool positions = i.Has("positions") || r.Has("atEntry");
            J[] plan = positions ? i.At("positions").Items() : null;
            J[] actual = positions ? r.At("atEntry").Items() : null;
            Check(!positions || plan.Length == roster.Length && actual.Length == ids.Length, "Invalid placement count");
            Check(ids.Length > 0 && roster.Length == i.Int("units"), "Invalid roster count");
            var seen = new HashSet<long>();
            int entered = 0;
            for (int k = 0; k < roster.Length; k++)
            {
                J u = roster[k];
                long id = u.Id();
                Check(id > 0 && seen.Add(id) && !removed.Contains(id) && (!positions || plan[k].Id() == id), "Invalid admission ID");
                if (u.Yes("follower"))
                {
                    if (u.Yes("boss") && u.Has("leaves") && u.Int("leaves") == wave)
                    {
                        Check(wave % 10 == 0 && u.Text("tier") == "boss", "Unexpected follower expiry");
                        continue;
                    }
                    followers++;
                }
                else
                {
                    var traits = u.At("traits").Items().Select(trait => trait.Text("id")).ToHashSet();
                    paid += traits.Contains("14") ? 0 : traits.Contains("32") ? 2 : 1;
                    var marks = u.At("imprints").Items().ToDictionary(m => m.Text("id"), m => m.Int("level"));
                    long level = u.Id("level");
                    Check(level > 0 && marks.Values.All(v => v >= 1 && v <= 5), "Invalid level or imprint");
                    if (u.Maybe("owner") == "W09") phantom = Math.Max(phantom, level);
                    else if (u.Maybe("owner") == "A09")
                    {
                        if (level > seraph) { seraph = level; overlord = marks.GetValueOrDefault("overlord"); }
                    }
                    else if (u.Text("symbol") == "A" && u.Text("grade") is "advanced" or "rare" &&
                             marks.ContainsKey("blind") && marks.ContainsKey("earthquake")) dual++;
                }
                Check(ids[entered].GetInt64() == id, "Wrong admission order");
                if (positions) Position(wave, u, plan[k], actual[entered]);
                entered++;
            }
            int fighters = entered - followers;
            Check(entered == ids.Length && fighters == r.Int("fighters") && paid == i.Int("paid") &&
                  paid <= inputs.At("profile").Int("paidSlots"), "Wrong admission or slot use");
            var expected = new { phantom, seraph, overlord, followers, dual, paid };
            Check(r.At("lineup").Same(JsonSerializer.SerializeToElement(expected)), "Wrong observed formation");
            return new Row {
                ["wave"] = wave, ["gold"] = i.Id("gold"), ["essence"] = i.Id("essence"), ["phantom"] = phantom,
                ["seraph"] = seraph, ["overlord"] = overlord, ["followers"] = followers, ["dual"] = dual,
                ["paid"] = paid, ["fighters"] = fighters
            };
        }

        void Position(int wave, J u, J p, J actual)
        {
            Check(actual.Id() == u.Id() && Actions.InsideField(inputs.At("deployment"), p), "Invalid formation target");
            var row = new Row {
                ["wave"] = wave, ["unit_id"] = u.Id(), ["role"] = p.Text("role"),
                ["symbol"] = u.Maybe("symbol") ?? u.Maybe("kind"), ["grade"] = u.Maybe("grade") ?? u.Maybe("tier"),
                ["owner"] = u.Maybe("owner"), ["character"] = u.Maybe("kind"), ["level"] = "", ["rank"] = "",
                ["awakenings"] = "", ["slots"] = "", ["imprints"] = ""
            };
            if (!u.Yes("follower") && u.Has("rank"))
            {
                string family = u.Text("symbol") + "/" + u.Text("grade");
                int rank = u.Int("rank");
                string key = rank switch {
                    1 => book.At("families").Text(family), 2 => u.Text("form"), _ => book.At("owners").Text(u.Text("owner"))
                };
                J form = book.At("forms").At(key), labels = inputs.At("labels").At("imprint");
                J[] marks = u.At("imprints").Items();
                Check(form.Text("family") == family && form.Int("rank") == rank && marks.Length <= form.Int("slots"),
                      "Invalid form or mark capacity");
                row["character"] = form.Text("name");
                row["level"] = u.Id("level");
                row["rank"] = rank;
                if (u.Has("awakened")) row["awakenings"] = u.Int("awakened");
                row["slots"] = form.Int("slots");
                row["imprints"] = string.Join(" | ", marks.Select(m => labels.Text(m.Text("id")) + " Lv" + m.Int("level")));
            }
            double x = p.Num("x"), y = p.Num("y"), px = p.Num("placedX"), py = p.Num("placedY");
            double ax = actual.Num("x"), ay = actual.Num("y");
            row["target_x"] = x; row["target_y"] = y;
            row["placed_x"] = px; row["placed_y"] = py;
            row["entry_x"] = ax; row["entry_y"] = ay;
            double Distance(double dx, double dy) => Math.Round(Math.Sqrt(dx * dx + dy * dy), 3);
            row["displacement"] = Distance(px - x, py - y);
            row["entry_shift"] = Distance(ax - px, ay - py);
            formation.Add(row);
        }

        internal void Close(Row lineup, J end, List<string> speeds, Dictionary<string, int> counts, double interval)
        {
            J notice = end.Opt("notice");
            int wave = end.Int("wave");
            double elapsed = end.Num("elapsed");
            var row = new Row(lineup) {
                ["encounter"] = wave >= 100 && wave % 50 == 0 ? "gatekeeper" : wave % 10 == 0 ? "boss" :
                                wave % 10 == 5 ? "judgement" : "ordinary",
                ["result"] = notice.Missing() ? "unknown" : notice.Flag("victory") ? "win" : "loss",
                ["hp"] = end.Int("hp"), ["hp_drop"] = end.Flag("hpDrop"), ["shield"] = end.Flag("shield"),
                ["native_speeds"] = speeds.Count == 0 ? "unobserved" : string.Join(" > ", speeds),
                ["seconds"] = Math.Round(elapsed, 3), ["spins"] = counts.GetValueOrDefault("spin"),
                ["stone_spins"] = counts.GetValueOrDefault("stone_spin"), ["nudges"] = counts.GetValueOrDefault("nudge"),
                ["intakes"] = counts.GetValueOrDefault("intake") + current.grouped, ["purchases"] = counts.GetValueOrDefault("shop_buy"),
                ["actions"] = counts.Values.Sum(), ["preparation_seconds"] = Math.Round(interval - elapsed, 3),
                ["total_seconds"] = Math.Round(interval, 3), ["lost_fighters"] = end.Int("lost"),
                ["game_seconds"] = notice.Has("duration") ? notice.Num("duration") : ""
            };
            if (options.Has("absorption") || options.Has("bulk"))
                foreach (var pair in Metrics(current)) row.Add("absorb_" + pair.Key, pair.Value);
            current = new Transfers();
            waves.Add(row);
        }
    }
}
