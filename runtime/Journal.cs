// Stream the original receipts before trusting a checkpoint or publishing a report.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using J = System.Text.Json.JsonElement;
using Row = System.Collections.Generic.Dictionary<string, object>;
using static AutoBound.Data;

namespace AutoBound
{
    internal sealed class Journal
    {
        readonly string folder;
        readonly J inputs, options, result, files;
        readonly Actions actions;
        readonly Reports reports;
        readonly Dictionary<string, int> counts = new(), waveCounts = new();
        readonly List<string> speeds = new();
        readonly SortedSet<int> observed = new();
        HashSet<long> checkpointOwned;
        int events, accepted, fighters, wins, losses, damage, resumed, lastDoor;
        int? hp, minimum, battle;
        long frame;
        double at, opening, previousClose, combat;
        bool guarded, started, terminal, dropped, ended;
        Row deployed = new();
        internal J Reference { get; private set; }
        internal int Closed { get; private set; }

        Journal(string path, J inputs, J book, bool progress)
        {
            folder = path;
            this.inputs = inputs;
            string mods = Path.Combine(path, "mods");
            string driver = Path.Combine(mods, inputs.Text("mod"));
            J manifest = Data.Read(Path.Combine(path, "manifest.json"));
            Check(manifest.Text("mode") == "watch" && manifest.Int("schema") == 1 &&
                  manifest.Text("program") == Digest(Path.Combine(driver, "watch.lua")) &&
                  manifest.Text("patch") == Digest(Path.Combine(driver, "lovely.toml")), "Watch source changed");
            options = manifest.At("options");
            files = manifest.At("game");
            Installation.Validate(inputs, options.Text("build"), files, manifest.Maybe("catalog"));
            if (options.Has("controls"))
                Check(options.Int("controls") == inputs.Int("controls") && options.Has("absorption"), "Unknown controller version");
            if (options.Has("absorption"))
                Check(!options.Has("bulk") && options.Text("absorption") == "individual", "Unsupported absorption mode");
            string end = Path.Combine(mods, "result.json");
            if (!progress || File.Exists(end)) result = Data.Read(end);
            reports = new Reports(inputs, book, options);
            actions = new Actions(inputs, options, book, reports);
            foreach (var e in Records(Path.Combine(mods, "watch.jsonl"), result.Missing()))
            {
                try { Observe(e); }
                catch (Exception error)
                {
                    throw new InvalidDataException($"Invalid journal event {events} after W{Closed}. {error.Message}", error);
                }
            }
            Check(events > 0 && (result.Missing() || ended), "Missing startup or final receipt");
            if (!Reference.Missing() && !progress)
                Checkpoint.ReadSlot(folder, Reference, options.Text("build"), checkpointOwned);
        }

        internal static Journal Read(string path, J inputs, J book, bool progress) =>
            new Journal(path, inputs, book, progress);

        internal J Continue(int waves, string build, J current)
        {
            // Slot version, field, identities and locks are rechecked before the first preparation command.
            Check(files.Same(current) || Installation.Number(options.Text("build")) < Installation.Number(build),
                  "Checkpoint uses different game files for this build or a newer version");
            Check(!terminal && losses == 0 && (result.Missing() || result.Text("reason") is "horizon" or "operator" or "blocked"),
                  "Cannot continue a finished or defeated run");
            Check(!Reference.Missing(), "This session has no private checkpoint");
            Check(waves == 0 || waves > Reference.Int("after"), "Choose a wave later than the private checkpoint");
            return Checkpoint.ReadSlot(folder, Reference, options.Text("build"), checkpointOwned);
        }

        void Observe(J e)
        {
            string kind = e.Text("kind");
            J x = e.At("data");
            int wave = e.Int("wave");
            Check(!ended && e.Int("n") == ++events && e.Id("frame") >= frame && e.Num("t") >= at, "Journal order");
            frame = e.Id("frame");
            at = e.Num("t");
            if (events == 1)
            {
                Check(kind == "boot" && x.Same(options) && wave == 0, "Unknown startup settings");
                return;
            }
            Check(!terminal || kind == "end", "Play after defeat");
            if (started && kind != "end" && kind != "checkpoint") Check(wave == Closed + 1, "Wrong wave");
            switch (kind)
            {
                case "guard":
                    Check(!guarded && x.Text("identity") == "AutoBoundWatch", "Unexpected isolation");
                    guarded = true;
                    break;
                case "start":
                    Check(guarded && !started && actions.Pending == null && !options.Flag("inspect") &&
                          x.Int("stage") == 1 && x.Flag("endless") && x.Text("machine") == "nudge", "Wrong stage or profile");
                    hp = minimum = x.Int("hp");
                    if (options.Has("resume"))
                    {
                        Checkpoint.Validate(options.At("resume"), x.Int("wave"), hp.Value);
                        Check(options.At("resume").Same(x.At("resume")) && !x.Flag("empty") &&
                              x.Int("slots") == inputs.At("profile").Int("paidSlots") &&
                              (options.Int("waves") == 0 || options.Int("waves") > x.Int("wave")), "Invalid restoration");
                        Closed = resumed = x.Int("wave");
                    }
                    else Check(x.Int("wave") == 0 && x.Flag("empty") && !x.Has("resume"), "Expected fresh field");
                    actions.Start(x);
                    started = true;
                    opening = previousClose = at;
                    break;
                case "request":
                    Check(guarded && !options.Flag("inspect") && !battle.HasValue && x.Int("action") == accepted + 1 &&
                          started != x.Text("name").StartsWith("menu_", StringComparison.Ordinal), "Action outside preparation");
                    Check(x.Text("name") != "nudge" || !waveCounts.ContainsKey("nudge_unused"), "Repeated unused Nudge");
                    actions.Request(x, frame, at);
                    break;
                case "delivery": actions.Deliver(x, frame, at); break;
                case "accepted":
                    J info = actions.Info, receipt = x.At("receipt");
                    string name = actions.Accept(x, frame, at);
                    if (name == "battle")
                    {
                        Check(started && !battle.HasValue && receipt.Int("wave") == Closed + 1, "Unexpected battle");
                        battle = receipt.Int("wave");
                        fighters = receipt.Int("fighters");
                        deployed = reports.Admit(info, receipt, actions.Removed);
                    }
                    if (name == "door")
                    {
                        Check(Closed == 30 + 10 * info.Int("depth") && lastDoor != Closed, "Unexpected door wave");
                        lastDoor = Closed;
                    }
                    if (name == "nudge" || name == "nudge_unused") Check(receipt.Int("wave") == Closed + 1, "Wrong Nudge wave");
                    counts[name] = counts.GetValueOrDefault(name) + 1;
                    if (started) waveCounts[name] = waveCounts.GetValueOrDefault(name) + 1;
                    accepted++;
                    break;
                case "speed":
                    J native = x.At("native");
                    string speed = native.ValueKind == JsonValueKind.String ? native.GetString() : native.GetInt32() + "x";
                    Check(started && x.Flag("observed") && battle == Closed + 1 && actions.Pending == null &&
                          speeds.LastOrDefault() != speed, "Invalid speed observation");
                    if (speed != "unknown")
                    {
                        Check(native.GetInt32() >= 1 && native.GetInt32() <= 3, "Invalid native speed");
                        observed.Add(native.GetInt32());
                    }
                    speeds.Add(speed);
                    break;
                case "hp":
                    Check(started && x.Int("before") == hp && hp != x.Int("hp"), "Invalid HP");
                    dropped |= x.Int("hp") < hp;
                    hp = x.Int("hp");
                    minimum = Math.Min(minimum.Value, hp.Value);
                    break;
                case "closed": Close(x); break;
                case "checkpoint":
                    Check(started && Closed > resumed && actions.Pending == null && !battle.HasValue && !actions.Unsettled &&
                          waveCounts.Count == 0 && (wave == Closed || wave == Closed + 1) &&
                          (Reference.Missing() || Reference.Int("after") < Closed), "Misplaced checkpoint");
                    Checkpoint.Validate(x, Closed, hp.Value);
                    Reference = x;
                    checkpointOwned = new HashSet<long>(actions.Owned);
                    break;
                case "end":
                    string reason = x.Text("reason");
                    Check((result.Missing() || result.Same(x)) && guarded == x.Flag("isolated") && Closed == x.Int("closed") &&
                          x.Int("accepted") == accepted && x.Maybe("pending") == actions.Pending, "End envelope mismatch");
                    Check(reason is "operator" or "blocked" or "defeat" or "inspected" or "horizon", "Unknown stop");
                    Check(terminal == (reason == "defeat"), "Defeat mismatch");
                    if (reason == "horizon") Check(started && Closed > 0 && Closed == options.Int("waves") && !battle.HasValue, "Unreached goal");
                    if (reason == "inspected") Check(options.Flag("inspect") && guarded && accepted == 0, "Inspection sent input");
                    if (reason != "operator" && reason != "blocked") actions.Finish();
                    ended = true;
                    break;
                case "state": actions.State(x, frame, started, battle.HasValue, Closed); break;
                case "plan": case "transition": break;
                default: throw new InvalidDataException("Unknown journal event");
            }
        }

        void Close(J x)
        {
            Check(started && actions.Pending == null && battle == Closed + 1 && x.Int("wave") == battle &&
                  x.Int("hp") == hp && x.Flag("hpDrop") == dropped && x.Int("fighters") == fighters &&
                  x.Int("lost") >= 0 && x.Int("lost") <= fighters, "Inconsistent settlement");
            terminal = x.Flag("terminal");
            bool lost = false;
            if (x.Has("notice"))
            {
                J notice = x.At("notice");
                lost = !notice.Flag("victory");
                Check(notice.Int("wave") == battle && (!terminal || lost), "Invalid victory notice");
                if (lost) losses++; else wins++;
            }
            bool harm = dropped || x.Flag("shield");
            Check(x.Flag("pressure") == (harm || lost || fighters > 0 && 2 * x.Int("lost") >= fighters) &&
                  x.Text("outcome") == (terminal ? "defeat" : harm ? "damage" : "no base loss"), "Wave outcome mismatch");
            if (harm) damage++;
            double interval = at - previousClose;
            Check(x.Num("elapsed") >= 0 && x.Num("elapsed") <= interval, "Battle duration outside wave");
            combat += x.Num("elapsed");
            previousClose = at;
            reports.Close(deployed, x, speeds, waveCounts, interval);
            speeds.Clear();
            waveCounts.Clear();
            Closed++;
            dropped = false;
            battle = null;
        }

        object Display()
        {
            var log = new FileInfo(Path.Combine(folder, "mods", "progress.txt"));
            if (!log.Exists) return null;
            using var file = new FileStream(log.FullName, FileMode.Open, FileAccess.Read, FileShare.ReadWrite);
            long offset = Math.Max(0, file.Length - 4096);
            file.Position = offset;
            using var reader = new BinaryReader(file);
            byte[] bytes = reader.ReadBytes(4096);
            int end = Array.LastIndexOf(bytes, (byte)10);
            if (end <= 0) return null;
            int start = Array.LastIndexOf(bytes, (byte)10, end - 1) + 1;
            if (offset != 0 && start == 0) return null;
            return new { line = Utf8.GetString(bytes, start, end - start).TrimEnd('\r'),
                         updated_seconds_ago = Math.Round(Math.Max(0, (DateTime.UtcNow - log.LastWriteTimeUtc).TotalSeconds), 1) };
        }

        internal string Report(bool progress)
        {
            double elapsed = previousClose - opening;
            var row = new Row
            {
                ["reason"] = result.Missing() ? "unsealed" : result.Text("reason"),
                ["waves"] = Closed, ["actions"] = accepted, ["events"] = events,
                ["observed_wins"] = wins, ["observed_losses"] = losses, ["minimum_hp"] = minimum,
                ["damage_waves"] = damage, ["timing"] = new {
                    opening_s = started ? (double?)Math.Round(opening, 3) : null, closed_s = Math.Round(elapsed, 3),
                    preparation_s = Math.Round(elapsed - combat, 3), combat_s = Math.Round(combat, 3) }
            };
            if (!Reference.Missing())
            {
                row["checkpoint"] = Reference;
                row["checkpoint_owned"] = checkpointOwned.OrderBy(n => n).ToArray();
            }
            if (resumed != 0) { row["resumed_after"] = resumed; row["completed_here"] = Closed - resumed; }
            if (result.Missing())
            {
                row["terminal"] = terminal; row["hp"] = hp; row["battle"] = battle;
                row["pending"] = actions.Pending; row["next_step"] = actions.NextStep;
                row["last_frame"] = frame; row["last_event_s"] = Math.Round(at, 3);
                row["display"] = Display();
                row["last_lineup"] = deployed; row["target"] = options.Int("waves");
                row["current_speed"] = speeds.Count == 0 ? null : speeds.Last() == "unknown" ? (object)"unknown" : int.Parse(speeds.Last()[0].ToString());
            }
            else
            {
                row["transactions"] = counts; row["frames"] = frame; row["native_speeds"] = observed.ToArray();
                row["without_result"] = Closed - resumed - wins - losses;
                row["elapsed_s"] = Math.Round(at, 3); row["spin_gold"] = actions.SpinGold; row["shop_essence"] = actions.ShopCost;
                row["detail"] = result.Maybe("detail");
            }
            if (result.Missing() || !options.Flag("inspect") && (options.Has("absorption") || options.Has("bulk")))
                row["absorption"] = reports.Absorption(actions.Group);
            string json = JsonSerializer.Serialize(row, Pretty);
            if (!progress) reports.Write(folder, json);
            return json;
        }
    }
}
