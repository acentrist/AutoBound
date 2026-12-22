// Shared, strict JSON input for the player. Only whole journal lines are records.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using J = System.Text.Json.JsonElement;

namespace AutoBound
{
    internal static class Data
    {
        internal static readonly UTF8Encoding Utf8 = new UTF8Encoding(false, true);
        internal static readonly JsonSerializerOptions Pretty = new JsonSerializerOptions { WriteIndented = true };
        internal static void Check(bool ok, string message)
        {
            if (!ok) throw new InvalidDataException(message);
        }

        internal static string Hash(byte[] bytes) => Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
        internal static string Digest(string path)
        {
            using var file = File.OpenRead(path);
            using var sha = SHA256.Create();
            return Convert.ToHexString(sha.ComputeHash(file)).ToLowerInvariant();
        }

        internal static J Read(string path) => Parse(File.ReadAllBytes(path));
        internal static J Parse(ReadOnlyMemory<byte> bytes)
        {
            using var doc = JsonDocument.Parse(bytes, new JsonDocumentOptions { MaxDepth = 128 });
            Validate(doc.RootElement);
            return doc.RootElement.Clone();
        }

        static void Validate(J value)
        {
            switch (value.ValueKind)
            {
                case JsonValueKind.Object:
                    var seen = new HashSet<string>(StringComparer.Ordinal);
                    foreach (var pair in value.EnumerateObject())
                    {
                        Check(seen.Add(pair.Name), "Duplicate JSON field");
                        Validate(pair.Value);
                    }
                    break;
                case JsonValueKind.Array:
                    foreach (var item in value.EnumerateArray()) Validate(item);
                    break;
                case JsonValueKind.Number:
                    Check(double.IsFinite(value.GetDouble()), "Non-finite number");
                    break;
            }
        }

        internal static IEnumerable<J> Records(string path, bool allowTail)
        {
            using var file = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite);
            using var line = new MemoryStream();
            byte[] block = new byte[65536];
            int count;
            while ((count = file.Read(block, 0, block.Length)) != 0)
            {
                int offset = 0, end;
                while ((end = Array.IndexOf(block, (byte)10, offset, count - offset)) >= 0)
                {
                    line.Write(block, offset, end - offset);
                    yield return Parse(new ReadOnlyMemory<byte>(line.GetBuffer(), 0, (int)line.Length));
                    line.SetLength(0);
                    offset = end + 1;
                }
                line.Write(block, offset, count - offset);
            }
            Check(allowTail || line.Length == 0, "Incomplete last journal record");
        }

        internal static bool Missing(this J x) => x.ValueKind == JsonValueKind.Undefined;
        internal static J At(this J x, string key) => x.GetProperty(key);
        internal static J Opt(this J x, string key) =>
            x.ValueKind == JsonValueKind.Object && x.TryGetProperty(key, out var v) ? v : default;
        internal static bool Has(this J x, string key) => !x.Opt(key).Missing();
        internal static string Text(this J x, string key) => x.At(key).GetString() ?? throw new InvalidDataException(key);
        internal static string Maybe(this J x, string key) => x.Has(key) ? x.Text(key) : null;
        internal static int Int(this J x, string key) => x.At(key).GetInt32();
        internal static long Id(this J x, string key = "id") => x.At(key).GetInt64();
        internal static bool Flag(this J x, string key) => x.At(key).GetBoolean();
        internal static bool Yes(this J x, string key) => x.Has(key) && x.Flag(key);
        internal static double Num(this J x, string key) => x.At(key).GetDouble();

        // Empty Lua sequences are serialized as {}.
        internal static J[] Items(this J x)
        {
            if (x.ValueKind == JsonValueKind.Object && !x.EnumerateObject().Any()) return Array.Empty<J>();
            return x.EnumerateArray().ToArray();
        }

        internal static HashSet<long> Ids(this J x)
        {
            var ids = new HashSet<long>();
            foreach (var item in x.Items())
            {
                long n = item.GetInt64();
                Check(n > 0 && ids.Add(n), "Invalid or duplicate roster ID");
            }
            return ids;
        }

        internal static bool Same(this J x, J y)
        {
            if (x.ValueKind != y.ValueKind) return false;
            switch (x.ValueKind)
            {
                case JsonValueKind.Object:
                    return x.EnumerateObject().Count() == y.EnumerateObject().Count() &&
                        x.EnumerateObject().All(k => k.Value.Same(y.Opt(k.Name)));
                case JsonValueKind.Array:
                    return x.GetArrayLength() == y.GetArrayLength() &&
                        x.EnumerateArray().Select((item, i) => item.Same(y[i])).All(b => b);
                case JsonValueKind.String: return x.GetString() == y.GetString();
                case JsonValueKind.Number: return x.TryGetInt64(out long a) && y.TryGetInt64(out long b)
                    ? a == b : x.GetDouble() == y.GetDouble();
                default: return true;
            }
        }

        internal static void Create(string path, byte[] bytes)
        {
            using var output = File.Open(path, FileMode.CreateNew, FileAccess.Write, FileShare.None);
            output.Write(bytes, 0, bytes.Length);
        }
    }
}
