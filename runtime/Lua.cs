// Encode JSON values as Lua literals. Never evaluate code from a save or a journal.
using System;
using System.Globalization;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using J = System.Text.Json.JsonElement;
using static AutoBound.Data;

namespace AutoBound
{
    internal static class Lua
    {
        static string Quote(string value)
        {
            var text = new StringBuilder("\"");
            foreach (byte b in Utf8.GetBytes(value))
            {
                if (b >= 32 && b < 127 && b != '"' && b != '\\') text.Append((char)b);
                else text.Append('\\').Append(b.ToString("D3", CultureInfo.InvariantCulture));
            }
            return text.Append('"').ToString();
        }

        static string Key(string key, bool slot)
        {
            if (!slot || !key.StartsWith("#", StringComparison.Ordinal)) return Quote(key);
            if (key.StartsWith("##", StringComparison.Ordinal)) return Quote(key.Substring(1));
            string index = key.Substring(1);
            Check(Regex.IsMatch(index, @"\A(?:0|-?[1-9][0-9]{0,15})\z") &&
                  Math.Abs(long.Parse(index, CultureInfo.InvariantCulture)) < (1L << 53), "Invalid private slot index");
            return index;
        }

        internal static string Literal(J x, bool slot = false)
        {
            switch (x.ValueKind)
            {
                case JsonValueKind.String: return Quote(x.GetString());
                case JsonValueKind.Number:
                    if (x.TryGetInt64(out long integer)) return integer.ToString(CultureInfo.InvariantCulture);
                    return x.GetDouble().ToString("R", CultureInfo.InvariantCulture).Replace('E', 'e');
                case JsonValueKind.True:
                case JsonValueKind.False: return x.GetRawText();
                case JsonValueKind.Object:
                    var fields = x.EnumerateObject().OrderBy(p => p.Name, StringComparer.Ordinal)
                        .Select(p => "[" + Key(p.Name, slot) + "]=" + Literal(p.Value, slot));
                    return "{" + string.Join(",", fields) + "}";
                case JsonValueKind.Array when !slot:
                    return "{" + string.Join(",", x.EnumerateArray().Select(v => Literal(v))) + "}";
                case JsonValueKind.Null when !slot: return "nil";
                default: throw new FormatException("Invalid Lua input");
            }
        }

        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] delegate IntPtr NewState();
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] delegate void Close(IntPtr state);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] delegate int Load(IntPtr state, byte[] bytes, UIntPtr size, string name);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] delegate IntPtr Message(IntPtr state, int index, IntPtr size);

        // Use only the installed library matched to the reviewed game build. Compile without calling the chunk.
        internal static void Compile(string path, string expected, byte[] program)
        {
            Check(Digest(path) == expected, "Unreviewed LuaJIT library");
            IntPtr lib = NativeLibrary.Load(path);
            try
            {
                T Export<T>(string name) where T : Delegate =>
                    Marshal.GetDelegateForFunctionPointer<T>(NativeLibrary.GetExport(lib, name));
                var close = Export<Close>("lua_close");
                IntPtr vm = Export<NewState>("luaL_newstate")();
                Check(vm != IntPtr.Zero, "Cannot create LuaJIT state");
                try
                {
                    if (Export<Load>("luaL_loadbuffer")(vm, program, (UIntPtr)program.Length, "@watch.lua") != 0)
                        throw new FormatException(Marshal.PtrToStringUTF8(Export<Message>("lua_tolstring")(vm, -1, IntPtr.Zero)));
                }
                finally { close(vm); }
            }
            finally { NativeLibrary.Free(lib); }
        }
    }
}
