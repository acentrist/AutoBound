// Accumulate summaries while validating. Publish only after the entire journal and slot pass.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using J = System.Text.Json.JsonElement;
using Row = System.Collections.Generic.Dictionary<string, object>;
using static AutoBound.Data;

namespace AutoBound
{
    internal sealed partial class Reports
    {
        readonly J inputs, book, options;
        readonly List<Row> waves = new(), formation = new();
        readonly Dictionary<string, Duration> timings = new();
        readonly Dictionary<string, List<double>> transfers = new();
        readonly Dictionary<string, int> skipped = new(), reasons = new(), buttons = new();
        readonly Transfers total = new();
        Transfers current = new();
        double opened, drag, shopTime, emptyTime;
        int visits, empty, previews;
        bool traded;

        internal Reports(J inputs, J book, J options)
        {
            this.inputs = inputs;
            this.book = book;
            this.options = options;
        }

        sealed class Duration
        {
            public int count;
            public double total, before, input, receipt;
            public object Export() => new { count, total_s = Round(total), before_input_s = Round(before),
                                            input_s = Round(input), receipt_s = Round(receipt) };
        }

        sealed class Transfers
        {
            public int individual, locks, unlocks, groups, grouped;
            public double individualTime, lockTime, groupTime;
        }

        static double Round(double x) => Math.Round(x, 4);
        internal void Skipped() => previews++;
        internal void LegacySkip(string key) => skipped[key] = skipped.GetValueOrDefault(key) + 1;

        internal void Action(string name, J i, J r, double start, double first, double last, double end)
        {
            if (!timings.TryGetValue(name, out var d)) timings.Add(name, d = new Duration());
            d.count++;
            d.total += end - start;
            d.before += first - start;
            d.input += last - first;
            d.receipt += end - last;
            switch (name)
            {
                case "shop_open": opened = start; traded = false; break;
                case "shop_buy": case "shop_reroll": traded = true; break;
                case "shop_close":
                    visits++;
                    shopTime += end - opened;
                    if (!traded) { empty++; emptyTime += end - opened; }
                    break;
                case "absorb_drag": drag = start; break;
                case "absorb_lock":
                    foreach (var t in new[] { current, total })
                    {
                        t.lockTime += end - start;
                        if (r.Yes("skipped")) continue;
                        if (r.Flag("locked")) t.locks++; else t.unlocks++;
                    }
                    break;
                case "bulk_intake":
                    foreach (var t in new[] { current, total })
                    {
                        t.groups++;
                        t.grouped += r.Int("taken");
                        t.groupTime += end - drag;
                    }
                    break;
                case "intake":
                    string effect = i.Text("effect");
                    if (r.Has("singleReason") || r.Has("holdControl")) LegacyReason(i, r, effect);
                    if (!transfers.TryGetValue(effect, out var list)) transfers.Add(effect, list = new List<double>());
                    list.Add(end - drag);
                    total.individual++; current.individual++;
                    total.individualTime += end - drag;
                    current.individualTime += end - drag;
                    break;
            }
        }

        void LegacyReason(J i, J r, string effect)
        {
            string reason = r.Text("singleReason");
            Check(reason.Length > 0 && (effect == "convert" || effect == reason), "Unexpected single reason");
            if (r.Has("lockEstimate"))
            {
                J estimate = r.At("lockEstimate");
                int donors = estimate.Int("donors"), locks = estimate.Int("locks"), releases = estimate.Int("releases");
                Check(reason == "lock cost" && estimate.EnumerateObject().Count() == 3 &&
                      donors >= 4 && releases >= 0 && releases <= locks && donors + locks < i.Int("count"), "Invalid lock estimate");
            }
            reasons[reason] = reasons.GetValueOrDefault(reason) + 1;
            if (r.Has("holdControl"))
            {
                Check(Regex.IsMatch(r.Text("holdControl"), @"\Aimprint_absorbAll_[1-7]\z") && reason != "button", "Invalid hold button");
                buttons[reason] = buttons.GetValueOrDefault(reason) + 1;
            }
        }

        Row Metrics(Transfers t)
        {
            if (options.Has("absorption"))
                return new Row { ["individual"] = t.individual, ["individual_s"] = Math.Round(t.individualTime, 3),
                                 ["unlocks"] = t.unlocks, ["lock_s"] = Math.Round(t.lockTime, 3) };
            return new Row {
                ["individual"] = t.individual, ["groups"] = t.groups, ["grouped"] = t.grouped,
                ["locks"] = t.locks, ["unlocks"] = t.unlocks, ["individual_s"] = Math.Round(t.individualTime, 3),
                ["grouped_s"] = Math.Round(t.groupTime, 3), ["lock_s"] = Math.Round(t.lockTime, 3),
                ["grouped_with_locks_s"] = Math.Round(t.groupTime + t.lockTime, 3)
            };
        }

        internal Row Absorption(LegacyGroup group)
        {
            Row row = Metrics(total);
            if (group != null) row["unfinished"] = group.Progress;
            row["mode"] = options.Yes("bulk") ? "hold" : "individual";
            if (!options.Has("absorption"))
            {
                row["skipped"] = skipped;
                if (reasons.Count > 0)
                {
                    Check(reasons.Values.Sum() == total.individual, "Incomplete individual decisions");
                    row["individual_reasons"] = reasons;
                    row["individual_with_hold_control"] = buttons;
                }
            }
            return row;
        }

        static object Sample(List<double> values)
        {
            int n = values.Count;
            double sum = values.Sum();
            values.Sort();
            double median = (values[(n - 1) / 2] + values[n / 2]) / 2;
            return new { count = n, total_s = Round(sum), median_s = Round(median),
                         p95_s = Round(values[(int)Math.Ceiling(.95 * n) - 1]) };
        }

        static string Field(object value)
        {
            string s = Convert.ToString(value, CultureInfo.InvariantCulture) ?? "";
            return s.IndexOfAny(new[] { ',', '"', '\r', '\n' }) < 0 ? s : "\"" + s.Replace("\"", "\"\"") + "\"";
        }

        static string Csv(List<Row> rows)
        {
            var text = new StringBuilder();
            string[] keys = rows[0].Keys.ToArray();
            text.AppendLine(string.Join(",", keys));
            foreach (var row in rows) text.AppendLine(string.Join(",", keys.Select(k => Field(row[k]))));
            return text.ToString();
        }

        internal void Write(string folder, string json)
        {
            var details = new {
                shop = new { visits, skipped = previews, empty, empty_s = Round(emptyTime), total_s = Round(shopTime) },
                actions = timings.ToDictionary(p => p.Key, p => p.Value.Export()),
                transfers = transfers.ToDictionary(p => p.Key, p => Sample(p.Value))
            };
            void Publish(string name, string content)
            {
                string destination = Path.Combine(folder, name);
                string tmp = destination + "." + Guid.NewGuid().ToString("N") + ".tmp";
                Create(tmp, Utf8.GetBytes(content));
                File.Move(tmp, destination, true);
            }
            Publish("timing.json", JsonSerializer.Serialize(details, Pretty) + "\n");
            if (formation.Count != 0) Publish("formation.csv", Csv(formation));
            if (waves.Count != 0) Publish("waves.csv", Csv(waves));
            Publish("session.json", json + "\n");
        }
    }
}
