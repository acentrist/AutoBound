using System;
using System.Collections.Generic;
using System.Linq;
using J = System.Text.Json.JsonElement;
using static AutoBound.Data;

namespace AutoBound
{
    internal sealed partial class Actions
    {
        void Menu(string name, J i, J r)
        {
            if (name == "stand")
            {
                int Priority(J item)
                {
                    int rank = Array.IndexOf(stand, item.Text("id"));
                    Check(rank >= 0, "Unknown Stone");
                    return rank;
                }
                J source = i.At("stock");
                long wallet = i.Id("balance");
                J selected = source[i.Int("pos") - 1];
                J best = source.Items().Where(c => c.Id("cost") > 0 && c.Id("cost") <= wallet).OrderBy(Priority).First();
                Check(reserved == null && best.Same(selected) && Match(selected, r, "id", "key", "pos") &&
                      selected.Id("cost") == r.Id("reserved"), "Wrong Stone reservation");
                reserved = r.Text("key");
                balance = wallet - r.Id("reserved");
                Check(r.Id("balance") == wallet || r.Id("balance") == balance, "Stone reservation balance");
                return;
            }
            if (name.StartsWith("favorite_", StringComparison.Ordinal))
            {
                int slot = i.Int("slot");
                string key = i.Text("key");
                Check(slot == r.Int("slot") && slot is 1 or 2, "Wrong favorite slot");
                if (name is "favorite_pick" or "favorite_page")
                    Check(favorite == (slot, key, i.Int("page")), "Wrong rate-up picker");
                if (name == "favorite_page")
                    Check(r.Int("page") == i.Int("next") && Math.Abs(r.Int("page") - i.Int("page")) == 1, "Wrong favorite page");
                else Check(r.Text("key") == key, "Wrong favorite key");
                if (name == "favorite_pick")
                    Check(i.Int("cell") >= 1 && i.Int("cell") <= profile.Int("favoritesPerPage"), "Unknown favorite cell");
                if (name is "favorite_open" or "favorite_page") favorite = (slot, key, r.Int("page"));
                else { favorites[slot] = key; favorite = null; }
                return;
            }
            title = r.Text("screen");
            Check(name == "resume" ? options.Has("resume") && i.Text("screen") == "difficulty" && title == "field" :
                  i.Text("screen") == name && Strings(inputs.At("destinations").At(name)).Contains(title),
                  "Unexpected title destination");
        }

        HashSet<string> Inventory(J items)
        {
            string[] cards = Strings(items);
            var unique = cards.ToHashSet();
            Check(unique.Count == cards.Length && cards.Length <= rules.Int("slots"), "Invalid inventory");
            return unique;
        }

        static J Card(J i)
        {
            J selected = i.At("cards")[i.Int("pos") - 1];
            Check(!selected.Yes("locked"), "Locked card");
            return selected;
        }

        void Door(J i, J r)
        {
            string key = Card(i).Text("reward");
            int depth = i.Int("depth");
            bool complete = Inventory(i.At("held")).SetEquals(Strings(rules.At("targets")));
            Check(depth > 0 && key == r.Text("reward") && key is "gold" or "essence" or "core" &&
                  i.Flag("complete") == complete && (!i.Flag("late") || depth >= 12), "Wrong door");
            if (!i.Flag("late"))
            {
                string[] order = complete ? new[] { "gold", "essence", "core" } : new[] { "core", "gold", "essence" };
                var available = i.At("cards").Items().Where(v => !v.Yes("locked")).Select(v => v.Text("reward")).ToHashSet();
                Check(order.First(available.Contains) == key, "Wrong door priority");
            }
            Check(i.Id("gold") >= 0 && i.Id("essence") >= 0 &&
                  r.Id("gold") == i.Id("gold") + (key == "gold" ? 900 + 300L * depth : 0) &&
                  r.Id("essence") == i.Id("essence") + (key == "essence" ? 6 + 2L * depth : 0) &&
                  r.Flag("hand") == (key == "core"), "Wrong door payment");
        }

        string replacement;
        J deferred;
        HashSet<string> remaining;

        void Replacement(string name, J i, J r)
        {
            if (replacement == null)
            {
                Check(name is not ("inventory_open" or "core_confirm" or "core_discard" or "core_resume"),
                      "Replacement without a deferral");
                if (name == "core_defer")
                {
                    deferred = i;
                    remaining = Inventory(i.At("input").At("held"));
                    Check(remaining.Remove(i.At("choice").Text("discard")), "Missing discarded core");
                    replacement = "inventory_open";
                }
                return;
            }
            Check(name == replacement || replacement == "core_resume" && name == "core_select", "Interrupted core replacement");
            J hand = deferred.At("input"), pick = deferred.At("choice");
            if (name == "core_select")
            {
                J after = i.At("input");
                Check(Match(after, hand, "cards", "order") && remaining.SetEquals(Inventory(after.At("held"))) &&
                      Match(i.At("choice"), pick, "id"), "Wrong replacement");
                replacement = null;
                deferred = default;
                return;
            }
            if (name == "core_resume") Check(Match(i, hand, "cards") && Match(i, r, "cards"), "Replaced deferred hand");
            else
            {
                Check(i.Text("id") == pick.Text("discard") && Match(i, r, "id"), "Wrong discarded core");
                if (name == "core_confirm") Check(r.Flag("confirm"), "Unconfirmed replacement");
                if (name == "core_discard")
                    Check(r.Int("held") == rules.Int("slots") - 1 && remaining.SetEquals(Inventory(r.At("remaining"))),
                          "Wrong remaining inventory");
            }
            replacement = name switch
            {
                "inventory_open" => "core_confirm", "core_confirm" => "core_discard",
                "core_discard" => "core_resume", _ => "core_select"
            };
        }

        void CoreChoice(string name, J i, J r)
        {
            J view = i.At("input"), pick = i.At("choice");
            var before = Inventory(view.At("held"));
            bool full = before.Count == rules.Int("slots");
            string kind = pick.Has("discard") ? "defer" : pick.Text("kind");
            Check(name == "core_" + kind, "Wrong core choice");
            if (kind == "park") Check(full && !view.Flag("canSkip"), "Wrong parked hand");
            if (kind == "skip") Check(view.Flag("canSkip"), "Missing skip");
            if (pick.Yes("temporary")) Check(kind == "select" && !full && !view.Flag("canSkip"), "Invalid temporary core");
            if (kind is "defer" or "select")
            {
                string key = pick.Text("id");
                int pos = pick.Int("pos");
                Check(pick.Text("kind") == "select" && pos >= 1 && pos <= 3 && view.At("cards")[pos - 1].GetString() == key
                      && !before.Contains(key), "Wrong core card");
                if (kind == "defer") Check(full && before.Contains(pick.Text("discard")), "Unfounded replacement");
                else before.Add(key);
            }
            long price = kind == "reroll" ? view.Id("price") : 0;
            Check(price >= 0 && view.Id("essence") >= price && r.Id("essence") == view.Id("essence") - price &&
                  r.Int("free") == view.Int("free") - (kind == "reroll" && price == 0 ? 1 : 0) && r.Int("free") >= 0 &&
                  before.SetEquals(Inventory(r.At("held"))) &&
                  r.Int("order") == view.Int("order") - (kind is "reroll" or "defer" or "park" ? 1 : 0), "Core outcome mismatch");
        }

        void Transaction(string name, J i, J r)
        {
            switch (name)
            {
                case "core_select": case "core_defer": case "core_park": case "core_skip": case "core_reroll":
                    CoreChoice(name, i, r);
                    break;
                case "inventory_open": case "core_confirm": case "core_discard": case "core_resume":
                    break; // Checked by Replacement across consecutive actions.
                case "shop_open": case "shop_close": case "stone_open":
                    Check(r.Flag("open") == i.Flag("open") && i.Flag("open") == (name != "shop_close"), "Unexpected section");
                    active = name == "shop_open" ? "shop" : name == "stone_open" ? "stones" : "field";
                    break;
                case "shop_buy": case "shop_reroll":
                    long cost = i.Id("cost");
                    Check(cost >= 0 && i.Id("essence") >= cost && r.Id("essence") == i.Id("essence") - cost, "Wrong shop cost");
                    if (name == "shop_buy") Check(Match(i, r, "id") && r.Int("level") == i.Int("level") + 1, "Wrong purchase");
                    ShopCost += cost;
                    break;
                case "door": Door(i, r); break;
                case "hire_open":
                    Check(r.Id("gold") == i.Id("gold") - rules.Int("contract") && r.Id("cost") == rules.Int("contract"),
                          "Merc Contract cost");
                    break;
                case "hire_pick": case "omen":
                    J card = Card(i);
                    Check(Match(card, r, "grade") && card.Text("sym") == r.Text("symbol") &&
                          (!card.Has("trait") || Match(card, r, "trait")), "Wrong recruit");
                    break;
                case "promote":
                    Check(Match(i, r, "id", "rank", "form") && i.Int("rank") is 2 or 3 && Match(Card(i), r, "trait") &&
                          r.Int("traits") == i.Int("traits") + 1, "Wrong promotion");
                    break;
                case "awaken":
                    Check(Match(i, r, "id") && r.At("choice").Same(i.At("cards")[i.Int("pos") - 1]) &&
                          i.Int("stage") >= 0 && r.Int("stage") == i.Int("stage") + 1, "Wrong awakening");
                    break;
                default: throw new FormatException("Unknown transaction " + name);
            }
        }
    }
}
