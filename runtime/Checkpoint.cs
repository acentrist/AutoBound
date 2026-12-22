using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using J = System.Text.Json.JsonElement;
using static AutoBound.Data;

namespace AutoBound
{
    internal static class Checkpoint
    {
        const int MaximumBytes = 32 * 1024 * 1024;
        const long FirstUnsafeIndex = 1L << 53;

        internal static string Latest(string runs)
        {
            // Choose one folder. A defeated or damaged latest session must not fall back to an older run.
            var candidates = new List<FileInfo>();
            if (Directory.Exists(runs))
                foreach (var folder in new DirectoryInfo(runs).EnumerateDirectories("watch-*"))
                {
                    var mods = new DirectoryInfo(Path.Combine(folder.FullName, "mods"));
                    if (!mods.Exists || !File.Exists(Path.Combine(folder.FullName, "manifest.json"))) continue;
                    candidates.AddRange(mods.EnumerateFiles("checkpoint-*.json")
                        .Where(f => Regex.IsMatch(f.Name, @"\Acheckpoint-[1-9][0-9]*\.json\z")));
                }
            Check(candidates.Count > 0, "No private checkpoint found. Start a fresh game with AutoBound.cmd.");
            return candidates.OrderByDescending(f => f.LastWriteTimeUtc)
                .ThenByDescending(f => f.FullName, StringComparer.Ordinal).First().Directory.Parent.FullName;
        }

        internal static void Validate(J receipt, int wave, int hp)
        {
            Check(receipt.EnumerateObject().Count() == 4 && wave > 0 && receipt.Int("after") == wave &&
                  hp > 0 && receipt.Int("hp") == hp && receipt.Int("bytes") > 0 && receipt.Int("bytes") <= MaximumBytes &&
                  Regex.IsMatch(receipt.Text("sha256"), @"\A[a-f0-9]{64}\z"), "Invalid private checkpoint receipt");
        }

        internal static J ReadSlot(string folder, J receipt, string build, HashSet<long> owned)
        {
            int wave = receipt.Int("after"), hp = receipt.Int("hp");
            Validate(receipt, wave, hp);
            string path = Path.Combine(folder, "mods", $"checkpoint-{wave}.json");
            var file = new FileInfo(path);
            Check(file.Exists && file.LinkTarget == null && file.Directory.LinkTarget == null &&
                  file.Length == receipt.Int("bytes"), "Missing or truncated private checkpoint");
            byte[] bytes = File.ReadAllBytes(path);
            Check(bytes.Length == receipt.Int("bytes") && Hash(bytes) == receipt.Text("sha256"),
                  "Private checkpoint digest mismatch");
            J record = Parse(bytes);
            Check(record.Int("schema") == 1 && record.Text("build") == build && record.Int("stage") == 1 &&
                  record.Flag("endless") && record.Text("machine") == "nudge" && record.Int("after") == wave &&
                  record.Int("hp") == hp, "Wrong private checkpoint");
            J save = record.At("slot"), state = record.At("state"), data = save.At("state");
            J field = state.At("field"), board = data.At("battlefield"), money = data.At("economy");
            Check(save.Int("version") == 1 && save.Int("difficulty") == 3 && save.Int("stage") == 1 &&
                  save.Int("wave") == wave + 1 && field.Int("wave") == wave && data.Text("machine") == "nudge" &&
                  data.At("endless").At("seed").Same(state.At("seed")) && board.Int("baseHP") == hp,
                  "Private slot does not match the stage, map, machine or wave");
            field.Flag("pressure");
            void Balance(string key, string observed) =>
                Check(money.Id(key) >= 0 && money.Id(key) == state.Id(observed), "Private slot has different resources");
            Balance("coins", "gold"); Balance("jungsu", "essence");
            Balance("freeSpinCredits", "credits"); Balance("spinsLeft", "spins");
            J grid = data.At("slot").At("grid");
            string code = "";
            for (int i = 1; i <= 3; i++)
                for (int j = 1; j <= 3; j++)
                {
                    string cell = grid.At("#" + i).Text("#" + j);
                    code += cell == "Joker" ? "J" : cell;
                }
            Check(code == state.Text("grid") && Regex.IsMatch(code, @"\A[WASMDHJ]{9}\z"), "Different saved grid");

            J[] units = field.At("units").Items(), detail = state.At("detail").Items();
            J roster = board.At("rosterUnits");
            Check(units.Length > 0 && units.Length == detail.Length && units.Length == roster.EnumerateObject().Count(),
                  "Invalid private roster");
            var seen = new HashSet<long>();
            var locked = new HashSet<long>();
            long last = state.Id("last");
            for (int i = 0; i < units.Length; i++)
            {
                J unit = units[i], native = roster.At("#" + (i + 1));
                long id = unit.Id();
                Check(id > 0 && id <= last && last < FirstUnsafeIndex && seen.Add(id) &&
                      detail[i].Flag("locked") == native.Yes("absorbLocked") &&
                      unit.Yes("follower") == native.Yes("isShadowMinion"), "Invalid private identity");
                if (unit.Yes("follower"))
                    Check(unit.Text("kind") == native.Text("kind"), "Wrong private follower");
                else
                {
                    Check(unit.Text("symbol") == native.Text("sym") && unit.Text("grade") == native.Text("grade") &&
                          unit.Int("rank") == native.Int("rank") && unit.Id("level") == native.Id("absorbLV"),
                          "Wrong private character");
                    if (detail[i].Flag("locked")) locked.Add(id);
                }
            }
            Check(owned.SetEquals(state.At("owned").Ids()) && owned.IsSubsetOf(locked), "Private lock journal mismatch");
            return record;
        }
    }
}
