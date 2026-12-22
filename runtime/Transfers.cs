using System;
using System.Collections.Generic;
using J = System.Text.Json.JsonElement;
using static AutoBound.Data;

namespace AutoBound
{
    internal sealed partial class Actions
    {
        internal HashSet<long> Owned { get; } = new();
        internal HashSet<long> Removed { get; } = new();
        J preview, retry;
        int recovery;
        long blocker;

        void CheckTransfer(string name, J i)
        {
            Check(preview.Missing() || name == "intake", "Outstanding absorption preview");
            bool separate = name == "place" && i.Maybe("role") == "separate";
            bool expected = recovery switch
            {
                0 => !separate,
                1 => name == "absorb_mode" && !i.Flag("enabled"),
                2 => separate && i.Id() == retry.Id("receiver") && i.Id("donor") == retry.Id("victim") && i.Id("other") == blocker,
                3 => name == "absorb_mode" && i.Flag("enabled"),
                4 => name == "absorb_drag" && i.Same(retry),
                _ => false
            };
            Check(expected, "Unexpected receiver recovery");
            if (name == "absorb_lock")
                Check(i.Id() > 0 && !Removed.Contains(i.Id()) && i.Flag("enabled") != Owned.Contains(i.Id()) &&
                      (options.Yes("bulk") || !i.Flag("enabled")), "Unexpected lock ownership");
            if (name == "absorb_drag")
            {
                long donor = i.Id("victim"), receiver = i.Id("receiver");
                Check(donor > 0 && receiver > 0 && donor != receiver && !Owned.Contains(donor) &&
                      !Removed.Contains(donor) && !Removed.Contains(receiver), "Locked, reused or invalid donor");
            }
            if (name == "intake") Check(preview.Same(i), "Intake differs from preview");
        }

        void Transfer(string name, J i, J r)
        {
            if (recovery != 0)
            {
                Check(!r.Yes("returned"), "Repeated donor return");
                if (++recovery > 4) { recovery = 0; retry = default; }
            }
            switch (name)
            {
                case "absorb_mode":
                    Check(i.Flag("enabled") == r.Flag("enabled"), "Wrong absorption mode");
                    break;
                case "absorb_lock":
                    Check(Match(i, r, "id", "count") && i.Int("count") >= 2 && i.Flag("before") != i.Flag("enabled") &&
                          r.Yes("skipped") == dismissed && r.Flag("locked") == i.Flag(dismissed ? "before" : "enabled"),
                          "Wrong lock receipt");
                    if (dismissed) reports.LegacySkip("lock");
                    else if (r.Flag("locked")) Owned.Add(i.Id());
                    else Owned.Remove(i.Id());
                    break;
                case "absorb_drag":
                    Check(Match(i, r, "victim", "receiver", "signature") && r.Yes("returned") == returned,
                          "Wrong intake preview");
                    if (!returned) { preview = i; break; }
                    blocker = r.Id("other");
                    Check(blocker > 0 && blocker != i.Id("victim") && blocker != i.Id("receiver") && !Removed.Contains(blocker)
                          && i.Int("count") >= 3 && i.Int("count") == r.Int("count"), "Unconfirmed donor return");
                    retry = i;
                    recovery = 1;
                    break;
                case "intake":
                    Check(i.Id("receiver") == r.Id() && i.Id("expected") == r.Id("level") && r.Id("level") > 0 &&
                          Match(i, r, "marks") && i.Int("count") - 1 == r.Int("count") && r.Int("count") >= 1
                          && Removed.Add(i.Id("victim")), "Intake mismatch");
                    preview = default;
                    break;
                case "place":
                    J field = inputs.At("deployment"), original = i.Opt("nominal");
                    bool Near(J a, J b) => Math.Pow(a.Num("x") - b.Num("x"), 2) + Math.Pow(a.Num("y") - b.Num("y"), 2)
                                           <= Math.Pow(field.Num("radius"), 2);
                    if (i.Maybe("role") == "separate") Check(InsideField(field, i, field.Int("inset")), "Unsafe placement");
                    if (!original.Missing()) Check(InsideField(field, i) && Match(i, original, "id", "role") && Near(i, original),
                                                   "Placement outside formation");
                    Check(i.Id() == r.Id() && Near(i, r) && !Removed.Contains(i.Id()), "Placement mismatch");
                    break;
            }
        }

        internal static bool InsideField(J field, J p, int inset = 0) =>
            p.Num("x") >= field.Int("left") + inset && p.Num("x") <= field.Int("right") - inset &&
            p.Num("y") >= field.Int("top") + inset && p.Num("y") <= field.Int("bottom") - inset;
    }
}
