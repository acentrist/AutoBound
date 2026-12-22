using System;
using System.Collections.Generic;
using System.IO;
using System.Text.Json;
using J = System.Text.Json.JsonElement;
using static AutoBound.Data;

namespace AutoBound
{
    public sealed class Player
    {
        readonly string root;
        readonly J inputs, book;
        public string Build => inputs.Text("build");
        public string InstalledBuild { get; private set; }
        public int SteamId => inputs.Int("app");

        public Player(string checkout)
        {
            root = Path.GetFullPath(checkout);
            string path = Path.Combine(root, "runtime", "inputs");
            byte[] data = File.ReadAllBytes(path + ".json");
            Check(Hash(data) == File.ReadAllText(path + ".sha256").Trim(), "Player input digest mismatch");
            inputs = Parse(data);
            Check(inputs.Int("schema") == 1 && inputs.Text("mod") == "AutoBound", "Unknown player inputs");
            book = Parse(Asset(inputs.At("roster")));
            Check(book.Text("build") == Build, "Wrong roster build");
        }

        byte[] Asset(J source)
        {
            string path = Path.GetFullPath(source.Text("path"), root);
            Check(Inside(root, path), "Player asset outside checkout");
            byte[] bytes = File.ReadAllBytes(path);
            Check(Hash(bytes) == source.Text("sha256"), "Unreviewed player input: " + source.Text("path"));
            return bytes;
        }

        static bool Inside(string dir, string path)
        {
            string relative = Path.GetRelativePath(dir, path);
            return !Path.IsPathRooted(relative) && relative != ".." && !relative.StartsWith(".." + Path.DirectorySeparatorChar);
        }

        public void Assemble(string game, string run, int waves, bool trace, bool inspect, bool pointer, string resume)
        {
            game = Path.GetFullPath(game);
            run = Path.GetFullPath(run);
            Check(waves >= 0 && waves <= 9999, "Invalid wave horizon");
            Check(!Inside(game, run) && !Directory.Exists(run) && !File.Exists(run), "Use a fresh, separate run folder");
            var (build, filesOnDisk) = Installation.Inspect(game, inputs);
            InstalledBuild = build;
            var settings = new Dictionary<string, object>
            {
                ["waves"] = waves, ["inspect"] = inspect, ["trace"] = trace || inspect, ["build"] = build,
                ["pointer"] = pointer && !inspect, ["controls"] = inputs.Int("controls"), ["absorption"] = "individual"
            };
            J saved = default;
            if (!string.IsNullOrEmpty(resume))
            {
                Check(!inspect, "Cannot inspect and resume together");
                string source = resume == "latest" ? Checkpoint.Latest(Path.Combine(root, "runs")) : resume;
                var earlier = Journal.Read(source, inputs, book, true);
                saved = earlier.Continue(waves, build, filesOnDisk);
                settings["resume"] = earlier.Reference;
                Console.WriteLine($"Continuing after W{earlier.Reference.Int("after")} from {source}");
            }

            var lines = new List<string>
            {
                "local Expedition={}", "Expedition.deployment=" + Lua.Literal(inputs.At("deployment")),
                "local Watch=" + Lua.Literal(JsonSerializer.SerializeToElement(settings)),
                "Watch.profile=" + Lua.Literal(inputs.At("profile")), "Watch.routes=" + Lua.Literal(inputs.At("routes")),
                "Watch.labels=" + Lua.Literal(inputs.At("labels"))
            };
            if (!saved.Missing())
            {
                lines.Add("Watch.privateSlot=" + Lua.Literal(saved.At("slot"), true));
                lines.Add("Watch.expectedField=" + Lua.Literal(saved.At("state")));
            }
            var files = new Dictionary<string, string>();
            foreach (var entry in inputs.At("sources").EnumerateArray())
            {
                string name = entry.Text("name");
                if (name == inputs.Text("attach")) lines.Add("Expedition.book=" + Lua.Literal(book));
                lines.Add("-- " + name);
                lines.Add(Utf8.GetString(Asset(entry)).Replace("\r\n", "\n").Replace('\r', '\n'));
                files.Add(name, entry.Text("sha256"));
            }
            lines.Add("return true\n");
            byte[] program = Utf8.GetBytes(string.Join("\n", lines));
            byte[] patch = Asset(inputs.At("patch"));
            Lua.Compile(Path.Combine(game, "lua51.dll"), inputs.At("game").Text("lua51.dll"), program);

            var manifest = new { schema = 1, mode = "watch", game = filesOnDisk, catalog = Build, options = settings, files,
                                 program = Hash(program), patch = Hash(patch) };
            string stage = Path.Combine(Path.GetDirectoryName(run), ".assembling-" + Guid.NewGuid().ToString("N"));
            string target = Path.Combine(stage, "mods", inputs.Text("mod"));
            Directory.CreateDirectory(target);
            Create(Path.Combine(target, "watch.lua"), program);
            Create(Path.Combine(target, "lovely.toml"), patch);
            Create(Path.Combine(stage, "manifest.json"), Utf8.GetBytes(JsonSerializer.Serialize(manifest, Pretty) + "\n"));
            // Windows may briefly hold a freshly written directory open for indexing.
            for (int attempt = 0; ; attempt++)
            {
                try { Directory.Move(stage, run); break; }
                catch (Exception e) when ((e is UnauthorizedAccessException || e is IOException) &&
                    attempt < 5 && !Directory.Exists(run) && !File.Exists(run))
                {
                    System.Threading.Thread.Sleep(40 << attempt);
                }
            }
        }

        public string Report(string run, bool progress)
        {
            var journal = Journal.Read(Path.GetFullPath(run), inputs, book, progress);
            return journal.Report(progress);
        }
    }
}
