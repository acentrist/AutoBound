// Steam build numbers change for content updates. Keep executable checks separate.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using J = System.Text.Json.JsonElement;
using static AutoBound.Data;

namespace AutoBound
{
    internal static class Installation
    {
        const string Content = "Slotbound.dat";
        internal static long Number(string build)
        {
            Check(Regex.IsMatch(build, @"\A[1-9][0-9]{0,17}\z"), "Invalid Steam build ID");
            return long.Parse(build, CultureInfo.InvariantCulture);
        }

        // Validate recorded file provenance even when the game is no longer installed.
        internal static void Validate(J inputs, string build, J files, string catalog)
        {
            string reviewed = inputs.Text("build");
            bool updated = Number(build) > Number(reviewed);
            Check((build == reviewed && (catalog == null || catalog == reviewed)) || (updated && catalog == reviewed),
                  "Unknown player catalog or older Steam build");
            J expected = inputs.At("game");
            Check(files.EnumerateObject().Count() == expected.EnumerateObject().Count(), "Incomplete game file list");
            foreach (var pair in expected.EnumerateObject())
            {
                string hash = files.Text(pair.Name);
                if (updated && pair.Name == Content)
                    Check(Regex.IsMatch(hash, @"\A[a-f0-9]{64}\z"), "Missing game data digest");
                else Check(hash == pair.Value.GetString(), "Unexpected " + pair.Name +
                           ". Verify the Steam installation or update AutoBound.");
            }
        }

        internal static (string build, J files) Inspect(string game, J inputs)
        {
            int app = inputs.Int("app");
            string acf = File.ReadAllText(Path.Combine(game, "..", "..", $"appmanifest_{app}.acf"));
            string Entry(string key)
            {
                var matches = Regex.Matches(acf, "\"" + key + "\"\\s+\"([^\"]+)\"", RegexOptions.IgnoreCase);
                Check(matches.Count == 1, "Missing or ambiguous Steam " + key);
                return matches[0].Groups[1].Value;
            }
            Check(Entry("appid") == app.ToString(CultureInfo.InvariantCulture) &&
                  Entry("installdir").Equals("Slotbound", StringComparison.OrdinalIgnoreCase), "Wrong Steam installation");
            string build = Entry("buildid");
            var files = new Dictionary<string, string>();
            foreach (var pair in inputs.At("game").EnumerateObject())
                files.Add(pair.Name, Digest(Path.Combine(game, pair.Name)));
            J actual = JsonSerializer.SerializeToElement(files);
            Validate(inputs, build, actual, inputs.Text("build"));
            if (files[Content] != inputs.At("game").Text(Content))
            {
                Check(Entry("StateFlags") == "4", "Wait for Steam to finish updating Slotbound.");
                byte[] header = Encoding.ASCII.GetBytes(inputs.Text("dataHeader"));
                using var file = File.OpenRead(Path.Combine(game, Content));
                using var reader = new BinaryReader(file);
                Check(file.Length > header.Length && reader.ReadBytes(header.Length).SequenceEqual(header),
                      "Slotbound data format changed. Update AutoBound before playing.");
            }
            return (build, actual);
        }
    }
}
