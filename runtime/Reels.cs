using System;
using System.Collections.Generic;
using System.Linq;
using J = System.Text.Json.JsonElement;
using static AutoBound.Data;

namespace AutoBound
{
    internal sealed partial class Actions
    {
        readonly Dictionary<string, J> armed = new();
        readonly HashSet<string> used = new();
        readonly HashSet<int> stops = new();
        string stone, picker;
        J picked, spin, charge;
        string Core(string key) => rules.At("cores").Text(key);
        static bool Grid(string grid) => grid.Length == 9 && grid.All(c => "WASMDHJ".Contains(c));

        void Arm(string key, J target, bool opens, bool selects)
        {
            int index = Array.IndexOf(manual, key);
            Check(index >= 0 && !armed.ContainsKey(key) && !used.Contains(key) &&
                  armed.Keys.All(k => Array.IndexOf(manual, k) < index), "Duplicate or out-of-order manual core");
            if (key == Core("OldCrown") || key == Core("BanStamp"))
                Check(target.GetString().Length == 1 && "WASMDH".Contains(target.GetString()), "Invalid manual symbol");
            else Check(target.GetBoolean() && !opens && !selects, "Wrong manual toggle");
            if (selects)
            {
                Check(!opens && picker == key && picked.Same(target), "Wrong manual symbol");
                picker = null;
            }
            else Check(picker == null, "Unfinished symbol selection");
            if (opens) { picker = key; picked = target; }
            else armed.Add(key, target);
        }

        void Reels(string name, J i, J r, long frame, double at)
        {
            switch (name)
            {
                case "stone":
                    Check(stone == null && spin.Missing() && Match(i, r, "id") && i.Int("credits") + 1 == r.Int("credits"),
                          "Wrong Stone credit");
                    stone = i.Text("id");
                    active = "field";
                    break;
                case "arm": case "core_symbol":
                    Check(Match(i, r, "id") && (r.Yes("selecting") || Match(i, r, "target")), "Core not armed");
                    Arm(i.Text("id"), i.At("target"), r.Yes("selecting"), name == "core_symbol");
                    break;
                case "spin": case "stone_spin":
                    Check(spin.Missing() && stone == i.Maybe("stone") && (stone != null) == (name == "stone_spin"),
                          "Unsettled or mismatched spin");
                    J actual = i.At("armed");
                    string grid = i.Text("grid");
                    Check(Grid(grid) && actual.EnumerateObject().Count() == armed.Count &&
                          armed.All(k => k.Value.Same(actual.At(k.Key))), "Unconfirmed manual core");
                    string crown = actual.Maybe(Core("OldCrown")), ban = actual.Maybe(Core("BanStamp"));
                    Check((crown == null || grid.Contains(crown)) && (ban == null || grid.Contains(ban) && crown != ban),
                          "Missing or banned Crown symbol");
                    foreach (string key in new[] { Core("BanStamp"), Core("HammerOfFate") })
                        if (armed.ContainsKey(key)) used.Add(key);
                    long cost = r.Id("cost"), extra = r.Id("extra");
                    bool credit = i.Int("credits") > 0;
                    Check(r.Flag("active") && cost >= 0 && cost <= i.Id("price") &&
                          extra == (armed.ContainsKey(Core("X2")) ? rules.Int("surcharge") : 0) &&
                          r.Id("gold") == i.Id("gold") - cost - extra && r.Id("gold") >= 0, "Spin charge mismatch");
                    Check(r.Int("credits") == i.Int("credits") - (credit ? 1 : 0) && (!credit || cost == 0) &&
                          r.Id("paid") == i.Id("paid") + (cost > 0 ? 1 : 0) && (stone == null || credit && extra == 0),
                          "Spin counter mismatch");
                    SpinGold += cost + extra;
                    armed.Clear();
                    stone = null;
                    spin = i;
                    charge = r;
                    break;
                case "hammer_stop":
                    int col = r.Int("col"), min = rules.Int("firstStop"), max = rules.Int("stripLength");
                    Check(!spin.Missing() && col >= 1 && col <= 3 && stops.Add(col) && Match(i, r, "col", "requested") &&
                          r.Int("actual") >= min && r.Int("actual") <= max && r.Int("at") >= min &&
                          r.Int("at") <= i.Int("requested") && i.Int("requested") <= max, "Wrong Hammer stop");
                    break;
                case "nudge": Nudge(i, r, frame, at); break;
            }
        }

        void Settle(J x)
        {
            int delta = spin.Has("stone") ? 0 : 1;
            Check(!spin.Missing() && x.Opt("stone").Same(spin.Opt("stone")) &&
                  x.Id("total") == spin.Id("total") + delta && x.Id("index") == spin.Id("number") - 1 + delta &&
                  x.Id("left") == spin.Id("left") - delta && x.Id("paid") == charge.Id("paid") && Grid(x.Text("grid")) &&
                  stops.Count == (spin.At("armed").Has(Core("HammerOfFate")) ? 3 : 0), "Spin reveal mismatch");
            spin = charge = default;
            stops.Clear();
        }

        void Nudge(J i, J r, long frame, double at)
        {
            J choice = i.At("choice"), view = i.At("view");
            string before = view.Text("grid"), after = r.Text("grid");
            int col = choice.Int("col"), direction = choice.Int("direction");
            Check(spin.Missing() && choice.Text("kind") == "nudge" && Grid(before) && Grid(after) &&
                  col >= 1 && col <= 3 && direction is 1 or -1, "Missing Nudge reveal");
            if (i.Has("index"))
                Check(Match(i, r, "index", "total", "paid") && i.Id("index") >= 0 && i.Id("total") >= 0 && i.Id("paid") >= 0,
                      "Nudge counters changed");
            if (r.Has("unused"))
            {
                J proof = r.At("unused"), state = proof.At("before");
                Check(options.Has("controls") && control.Text("via") == "target" && !r.Has("torch") && before == after &&
                      proof.Id("frames") == frame - lastFrame && frame - lastFrame >= profile.Int("nudgeMinFrames") &&
                      proof.Num("elapsed") >= profile.Num("nudgeMinSeconds") && Math.Abs(at - last - proof.Num("elapsed")) < .1 &&
                      proof.At("after").Same(state) && state.Flag("enabled") && !state.Flag("used") && !state.Flag("active") &&
                      state.Int("col") == col && Match(state, r, "index", "total", "paid", "grid", "wave") &&
                      new[] { "gold", "essence", "credits", "left", "roster" }.All(k => state.Id(k) >= 0),
                      "Incomplete unused Nudge observation");
                return;
            }
            if (r.Has("torch"))
            {
                J torch = r.At("torch");
                string shift = torch.Text("shift"), mask = torch.Text("mask");
                Check(view.Flag("torch") && Grid(shift) && mask.Length == 9 && mask.Count(c => c == '1') >= 3 &&
                      Enumerable.Range(0, 9).All(k => mask[k] == '0' || mask[k] == '1' && shift[k] == after[k]),
                      "Invalid Torch reroll");
                after = shift;
            }
            for (int k = 0; k < 9; k++)
            {
                int source = k % 3 == col - 1 ? k - 3 * direction : k;
                if (source >= 0 && source < 9) Check(after[k] == before[source], "Unsettled Nudge");
            }
        }
    }
}
