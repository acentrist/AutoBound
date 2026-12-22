// Read-only support for checkpoints recorded before individual transfers became mandatory.
// This reader is never compiled into the Lua program and exposes no game control.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text.Json;
using J = System.Text.Json.JsonElement;
using static AutoBound.Data;

namespace AutoBound
{
    internal sealed class LegacyGroup
    {
        const int FoundationLevel = 235, LastTrainingLevel = 680;
        readonly HashSet<long> remaining, locked, survivors;
        readonly Dictionary<long, (int grade, int gain, int gold, int essence)> rewards = new();
        readonly long first, receiver;
        readonly J marks;
        readonly int[] order;
        long level, gold, essence, lastFrame;
        int taken;
        internal object Progress => new { observed = taken, remaining = remaining.Count };

        static (int grade, int gain, int gold, int essence) Reward(J unit)
        {
            int grade = unit.Text("grade") switch {
                "normal" => 1, "advanced" => 2, "rare" => 3, _ => throw new FormatException("Unknown donor grade")
            };
            int gain = 1 + grade, gold = 0, essence = 0;
            var seen = new HashSet<string>();
            foreach (var trait in unit.At("traits").Items())
            {
                string key = trait.Text("id");
                Check(seen.Add(key) && key is not ("14" or "32"), "Invalid historical donor trait");
                if (key is not ("12" or "13" or "18")) continue;
                int amount = int.Parse(trait.Text("value"), CultureInfo.InvariantCulture);
                Check(key == "18" ? amount is 50 or 75 or 100 or 150 or 250 : amount >= 1 && amount <= 5, "Invalid reward");
                if (key == "12") gain += amount;
                else if (key == "13") essence = amount;
                else gold = amount;
            }
            return (grade, gain, gold, essence);
        }

        internal LegacyGroup(J i, J book, HashSet<long> owned, HashSet<long> removed)
        {
            J p = i.At("plan"), preview = i.At("preview");
            var live = i.At("roster").Items().ToDictionary(u => u.Id());
            remaining = p.At("victims").Ids();
            first = p.Id("first");
            receiver = p.Id("receiver");
            locked = p.At("protect").Ids();
            var followers = live.Values.Where(u => u.Yes("follower")).Select(u => u.Id()).ToHashSet();
            survivors = locked.Union(followers).Append(receiver).ToHashSet();
            Check(followers.SetEquals(p.At("followers").Ids()) && locked.SetEquals(i.At("locked").Ids()) &&
                  survivors.Count == locked.Count + followers.Count + 1 && !survivors.Overlaps(remaining) &&
                  live.Keys.All(k => k > 0 && !removed.Contains(k)) && live.Keys.ToHashSet().SetEquals(remaining.Union(survivors)) &&
                  !owned.Overlaps(remaining), "Historical roster protection changed");
            Check(remaining.Count >= 4 && remaining.SetEquals(i.At("queue").Ids()) && first == i.At("queue")[0].GetInt64() &&
                  first == p.At("victims")[0].GetInt64(), "Unexpected historical transfer queue");

            J host = live[receiver], seed = live[first];
            level = host.Id("level");
            marks = host.At("imprints");
            var levels = marks.Items().ToDictionary(m => m.Text("id"), m => m.Int("level"));
            Check(host.Text("owner") is "W09" or "A09" && host.Text("grade") == "prism" &&
                  host.Int("rank") == 3 && host.Int("awakened") == 3 && level > 0 && level == p.Id("level") &&
                  levels.Count == 5 && levels.Values.All(n => n >= 1 && n <= 5) && marks.Same(p.At("marks")),
                  "Wrong historical recipient");
            Check(preview.Int("count") == live.Count && preview.Text("reason") is "train" or "capacity" &&
                  preview.Text("effect") == "convert" && marks.Same(preview.At("marks")) && preview.Id("receiver") == receiver &&
                  preview.Id("victim") == first && preview.Text("signature") == p.Text("signature") &&
                  seed.Text("signature") == p.Text("signature") && seed.Text("grade") == p.Text("grade"), "Wrong historical preview");

            var family = new Dictionary<int, string>();
            J[] declared = p.At("rewards").Items();
            Check(declared.Length == remaining.Count, "Wrong reward count");
            order = new int[remaining.Count];
            for (int k = 0; k < order.Length; k++)
            {
                long id = p.At("victims")[k].GetInt64();
                J unit = live[id];
                var reward = Reward(unit);
                rewards.Add(id, reward);
                int grade = order[k] = reward.grade;
                string symbol = unit.Text("symbol");
                family.TryAdd(grade, symbol);
                J form = book.At("forms").At(book.At("families").Text(symbol + "/" + unit.Text("grade")));
                Check(unit.Int("rank") == 1 && unit.Int("level") == 1 && unit.At("imprints").Items().Length == 0 &&
                      family[grade] == symbol && levels.GetValueOrDefault(unit.Text("signature"), 5) == 5 &&
                      form.Text("signature") == unit.Text("signature"), "Incompatible historical donor");
                Check(declared[k].Same(JsonSerializer.SerializeToElement(new { id, reward.gain, reward.gold, reward.essence })),
                      "Wrong historical donor rewards");
            }
            Check(order.SequenceEqual(order.OrderBy(v => v)) &&
                  order.SequenceEqual(i.At("queue").Items().Select(v => rewards[v.GetInt64()].grade)) &&
                  p.Int("gain") == rewards[first].gain && preview.Id("expected") == level + rewards[first].gain,
                  "Wrong historical donor order or gain");
            long final = level + rewards.Values.Sum(r => r.gain);
            if (host.Text("owner") == "W09")
                Check(!(level < FoundationLevel && final >= FoundationLevel || level <= LastTrainingLevel && final > LastTrainingLevel),
                      "Historical transfer crosses a Phantom threshold");
            gold = i.Id("gold");
            essence = i.Id("essence");
            Check(gold >= 0 && essence >= 0, "Invalid balance");
        }

        void Confirm(J x) => Check(x.Int("count") == survivors.Count + remaining.Count && x.Id("level") == level &&
                                   x.Id("gold") == gold && x.Id("essence") == essence && locked.SetEquals(x.At("locked").Ids()),
                                   "Wrong historical transfer result");

        internal void Step(J x, long frame)
        {
            long victim = x.Id("victim");
            Check(frame > lastFrame && remaining.Remove(victim) && (taken != 0 || victim == first) &&
                  rewards[victim].grade == order[taken], "Invalid historical removal");
            var reward = rewards[victim];
            lastFrame = frame;
            taken++;
            level += reward.gain;
            gold += reward.gold;
            essence += reward.essence;
            Confirm(x);
        }

        internal void Close(J r, HashSet<long> removed)
        {
            Check(remaining.Count == 0 && taken == r.Int("taken") && receiver == r.Id() &&
                  marks.Same(r.At("marks")) && survivors.SetEquals(r.At("remaining").Ids()), "Incomplete historical transfer");
            Confirm(r);
            removed.UnionWith(rewards.Keys);
        }
    }
}
