// Match each screen command with its delivery frames and observed outcome.
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using J = System.Text.Json.JsonElement;
using static AutoBound.Data;

namespace AutoBound
{
    internal sealed partial class Actions
    {
        readonly J inputs, rules, profile, options, book;
        internal LegacyGroup Group { get; private set; }
        readonly Reports reports;
        readonly Queue<string> steps = new();
        readonly Dictionary<int, string> favorites = new();
        readonly string[] manual, stand;
        string active = "field", title, reserved;
        (int slot, string key, int page)? favorite;
        long balance, lastFrame;
        double start, first, last;
        int number;
        bool delivered, dismissed, returned;
        J control;

        internal Actions(J inputs, J options, J book, Reports reports)
        {
            this.inputs = inputs;
            this.book = book;
            this.options = options;
            this.reports = reports;
            rules = inputs.At("audit");
            profile = inputs.At("profile");
            manual = Strings(rules.At("manual"));
            stand = Strings(rules.At("stand"));
        }

        internal string Pending { get; private set; }
        internal string NextStep => Pending == null ? null : steps.Count == 0 ? "receipt" : steps.Peek();
        internal J Info { get; private set; }
        internal long SpinGold { get; private set; }
        internal long ShopCost { get; private set; }
        internal bool Unsettled => !spin.Missing() || stone != null || !preview.Missing() || recovery != 0;
        static string[] Strings(J x) => x.Items().Select(v => v.GetString()).ToArray();
        static bool Match(J a, J b, params string[] keys) => keys.All(k => a.At(k).Same(b.At(k)));

        internal void Start(J x)
        {
            Check((title == "field" || title == null && !options.Has("resume")) && favorite == null, "Stage entry incomplete");
            if (options.Has("resume"))
            {
                Owned.UnionWith(x.At("owned").Ids());
                Check(Owned.IsSubsetOf(x.At("rosterIds").Ids()), "Missing restored lock owner");
            }
            if (favorites.Count > 0)
                Check(!favorites.Values.Except(Strings(x.At("favorites"))).Any(), "Missing chosen favorites");
            if (reserved != null) Check(x.Text("stone") == reserved && x.Id("balance") == balance, "Stone payment");
        }

        string Target(string name, J i, string id)
        {
            if (inputs.At("targets").Has(name)) return inputs.At("targets").Text(name);
            switch (name)
            {
                case "core_skip":
                    Check((id == "core_right" || id == "core_skip") && i.At("input").Flag("canSkip"), "Missing skip control");
                    return id;
                case "hire_open": case "inventory_open": case "arm":
                    var slot = Regex.Match(id, @"\Acore([1-9][0-9]*)\z");
                    Check(slot.Success && int.Parse(slot.Groups[1].Value) <= rules.Int("slots"), "Invalid core slot");
                    return id;
                case "menu_favorite_open": case "menu_favorite_on": return "fav" + i.Int("slot");
                case "menu_favorite_pick": return "favcell" + i.Int("cell");
                case "menu_favorite_page": return i.Int("next") < i.Int("page") ? "favpage1" : "favpage2";
                case "menu_stand": return "stone" + i.At("stock")[i.Int("pos") - 1].Int("pos");
                case "stone": return "stonequest" + i.Int("pos");
                case "core_select": return "core_card" + i.At("choice").Int("pos");
                case "core_symbol": return "symbol_" + i.Text("target");
                case "shop_buy": return "shop_sell" + i.Int("pos");
                case "hire_pick": case "omen": case "promote": return "class" + i.Int("pos");
                case "awaken": case "door": return "awakening" + i.Int("pos");
                case "intake":
                    string effect = i.Text("effect");
                    Check(effect is "insert" or "replace" or "upgrade" or "convert", "Unknown imprint effect");
                    Check(Regex.IsMatch(id, @"\Aimprint_" + effect + (effect == "convert" ? @"_[1-6]\z" : @"_[1-5]\z"))
                          && (!i.Has("index") || id.EndsWith("_" + i.Int("index"), StringComparison.Ordinal)), "Wrong imprint control");
                    return id;
                case "nudge":
                    J choice = i.At("choice");
                    return (choice.Int("direction") == 1 ? "nudge" : "reverse_nudge") + choice.Int("col");
                case "hammer_stop": return "reel" + i.Int("col");
                default: throw new FormatException("Unknown target " + name);
            }
        }

        internal void Request(J x, long frame, double at)
        {
            Check(Pending == null, "Overlapping actions");
            string name = Pending = x.Text("name");
            number = x.Int("action");
            Info = x.At("info");
            control = x.At("control");
            if (name == "bulk_intake")
            {
                Check(options.Yes("bulk") && !options.Has("controls") && preview.Same(Info.At("preview")) &&
                      control.Text("screen") == "modal" && control.Text("via") == "hold" && !control.Has("command") &&
                      Regex.IsMatch(control.Text("id"), @"\Aimprint_absorbAll_[1-7]\z"), "Invalid historical group control");
                Group = new LegacyGroup(Info, book, Owned, Removed);
                Begin("hold", frame, at);
                return;
            }
            J route = inputs.At("routes").At(name);
            string screen = route.Text("screen"), via = route.Text("via"), command = route.Maybe("command");
            Check(control.Text("screen") == screen, "Wrong screen");
            if (screen is "field" or "shop" or "stones") Check(screen == active, "Section not opened");
            if (name.StartsWith("menu_", StringComparison.Ordinal))
            {
                string origin = name.Substring(5);
                if (origin == "resume" || origin == "difficulty")
                {
                    Check(options.Has("resume") == (origin == "resume"), "Wrong new game or resume control");
                    origin = "difficulty";
                }
                if (!inputs.At("destinations").Has(origin)) origin = "nudge";
                Check(origin == (title ?? "title") && (favorite == null || name is "menu_favorite_page" or "menu_favorite_pick"),
                      "Unexpected title sequence");
            }
            string id = control.Text("id");
            Check(id == Target(name, Info, id), "Wrong displayed target");
            if (!options.Has("controls") && name == "nudge" && id.StartsWith("nudge", StringComparison.Ordinal)
                && control.Text("via") == "action") { via = "action"; command = id; }
            Check(control.Text("via") == via && control.Maybe("command") == command, "Wrong controller method");
            CheckTransfer(name, Info);
            Begin(via, frame, at);
        }

        void Begin(string via, long frame, double at)
        {
            if (via == "roster") { steps.Enqueue("lift"); steps.Enqueue("move"); steps.Enqueue("drop"); }
            else
            {
                if (via == "lock") steps.Enqueue("preview");
                steps.Enqueue("activate");
            }
            lastFrame = frame;
            start = at;
            delivered = dismissed = returned = false;
        }

        internal void Deliver(J x, long frame, double at)
        {
            Check(steps.Count > 0 && x.Int("action") == number && frame > lastFrame && x.At("control").Same(control),
                  "Unexpected delivery or same-frame action");
            string step = x.Text("step");
            if (Pending == "absorb_lock" && step == "dismiss" && NextStep == "activate") dismissed = true;
            else if (Pending == "absorb_drag" && step == "return" && options.Has("absorption") && NextStep != "lift")
                returned = true;
            else Check(steps.Dequeue() == step, "Delivery differs from visible intent");
            if (dismissed || returned) steps.Clear();
            if (!delivered) first = at;
            delivered = true;
            last = at;
            lastFrame = frame;
        }

        internal string Accept(J x, long frame, double at)
        {
            Check(Pending != null && steps.Count == 0 && delivered && frame > lastFrame &&
                  x.Int("action") == number && x.Text("name") == Pending, "Unconfirmed or reordered receipt");
            J r = x.At("receipt");
            Check(r.EnumerateObject().Any(), "Empty receipt");
            string name = Pending;
            Replacement(name, Info, r);
            if (name != "arm" && name != "core_symbol")
                Check(picker == null && (armed.Count == 0 || name == "spin"), "Interrupted manual spin");
            if (name.StartsWith("menu_", StringComparison.Ordinal)) Menu(name.Substring(5), Info, r);
            else if (name is "stone" or "arm" or "core_symbol" or "spin" or "stone_spin" or "hammer_stop" or "nudge")
                Reels(name, Info, r, frame, at);
            else if (name is "absorb_mode" or "absorb_lock" or "absorb_drag" or "intake" or "place")
                Transfer(name, Info, r);
            else if (name == "bulk_intake")
            {
                Group.Close(r, Removed);
                Group = null;
                preview = default;
            }
            else if (name == "battle")
            {
                Check(!Unsettled && r.Int("wave") == Info.Int("wave"), "Unexpected battle");
                used.Clear();
            }
            else Transaction(name, Info, r);
            if (name == "nudge" && r.Has("unused")) name = "nudge_unused";
            reports.Action(name, Info, r, start, first, last, at);
            Pending = null;
            Info = default;
            return name;
        }

        internal void State(J x, long frame, bool started, bool inBattle, int closed)
        {
            if (x.Has("shopSkipped"))
            {
                J skip = x.At("shopSkipped"), v = skip.At("offer");
                J[] cards = v.At("cards").Items();
                Check(started && Pending == null && !inBattle && spin.Missing() && active == "field" &&
                      skip.Int("cycle") == closed / 2 && v.Int("step") == 1 && cards.Length == 3 &&
                      v.Id("essence") >= 0 && v.Id("price") >= 0, "Invalid shop preview");
                v.Flag("free");
                foreach (var c in cards)
                    Check(c.Text("id").Length > 0 && c.Id("level") >= 0 && (!c.Flag("available") || c.Id("cost") >= 0),
                          "Invalid item preview");
                reports.Skipped();
            }
            else if (x.Has("holdSkipped"))
            {
                string reason = x.Text("holdSkipped");
                Check(Pending == null && options.Yes("bulk") && preview.Id("victim") == x.Id("victim")
                      && reason is "button" or "eligibility", "Unexpected hold fallback");
                reports.LegacySkip(reason);
            }
            else if (x.Has("absorbed"))
            {
                Check(Group != null && delivered && frame > lastFrame && x.Int("action") == number, "Unexpected historical group step");
                Group.Step(x.At("absorbed"), frame);
            }
            else if (x.Has("armed"))
            {
                Check(started && Pending == null && spin.Missing() && !inBattle, "Unexpected armed state");
                Arm(x.Text("armed"), x.At("target"), false, false);
            }
            else if (x.Maybe("settled") == "spin") Settle(x);
        }

        internal void Finish() =>
            Check(Pending == null && !Unsettled && replacement == null && picker == null && armed.Count == 0,
                  "Unfinished operation at shutdown");
    }
}
