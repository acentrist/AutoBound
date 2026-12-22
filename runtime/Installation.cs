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
            bool updated = Number(build) > Number(inputs.Text("build"));
            Check(updated || build == inputs.Text("build"), "Older Steam build");
            var files = new Dictionary<string, string>();
            foreach (var pair in inputs.At("game").EnumerateObject())
            {
                string hash = Digest(Path.Combine(game, pair.Name));
                if (!updated || pair.Name != Content)
                    Check(hash == pair.Value.GetString(), "Unexpected " + pair.Name +
                          ". Verify the Steam installation or update AutoBound.");
                files.Add(pair.Name, hash);
            }
            if (files[Content] != inputs.At("game").Text(Content))
            {
                Check(Entry("StateFlags") == "4", "Wait for Steam to finish updating Slotbound.");
                byte[] header = Encoding.ASCII.GetBytes(inputs.Text("dataHeader"));
                using var file = File.OpenRead(Path.Combine(game, Content));
                using var reader = new BinaryReader(file);
                Check(file.Length > header.Length && reader.ReadBytes(header.Length).SequenceEqual(header),
                      "Slotbound data format changed. Update AutoBound before playing.");
            }
            return (build, JsonSerializer.SerializeToElement(files));
        }
    }
}
