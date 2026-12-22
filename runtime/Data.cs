// Shared, strict JSON input for the player.
using System;
using System.Collections.Generic;
using System.IO;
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

        internal static J At(this J x, string key) => x.GetProperty(key);
        internal static string Text(this J x, string key) => x.At(key).GetString() ?? throw new InvalidDataException(key);
        internal static int Int(this J x, string key) => x.At(key).GetInt32();

        internal static void Create(string path, byte[] bytes)
        {
            using var output = File.Open(path, FileMode.CreateNew, FileAccess.Write, FileShare.None);
            output.Write(bytes, 0, bytes.Length);
        }
    }
}
