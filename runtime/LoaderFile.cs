// Identical Lovely builds can belong to different installations. Track the
// particular file we created, even when a later checkout handles cleanup.
using System;
using System.ComponentModel;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using Microsoft.Win32.SafeHandles;

namespace AutoBound
{
    public static class LoaderFile
    {
        [StructLayout(LayoutKind.Sequential)]
        struct FileInfo
        {
            public uint Attributes, CreatedLow, CreatedHigh, AccessLow, AccessHigh, WrittenLow, WrittenHigh;
            public uint Volume, SizeHigh, SizeLow, Links, IndexHigh, IndexLow;
        }

        [DllImport("kernel32.dll", SetLastError = true)]
        static extern bool GetFileInformationByHandle(SafeFileHandle handle, out FileInfo info);

        static string Identity(SafeFileHandle handle)
        {
            if (!GetFileInformationByHandle(handle, out var id))
                throw new Win32Exception(Marshal.GetLastWin32Error());
            if (id.Links != 1 || (id.IndexHigh | id.IndexLow) == 0 ||
                (id.Attributes & (uint)FileAttributes.ReparsePoint) != 0)
                throw new IOException("Expected a single file with a stable Windows file ID.");
            // NTFS can transfer the previous winmm.dll creation time to a
            // renamed file on a quick relaunch. Only the file ID survives.
            return $"{id.Volume:X8}-{id.IndexHigh:X8}{id.IndexLow:X8}";
        }

        public static string Identity(string path)
        {
            using var handle = File.OpenHandle(path);
            return Identity(handle);
        }

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        static extern SafeFileHandle CreateFileW(string path, uint access, FileShare share, IntPtr security,
            FileMode mode, uint flags, IntPtr template);

        [DllImport("kernel32.dll", SetLastError = true)]
        static extern bool SetFileInformationByHandle(SafeFileHandle file, int infoClass, ref byte info, uint size);

        // Check and remove through the same handle. A replacement at the same
        // path must never be deleted between verification and cleanup.
        public static bool RemoveIfOwned(string path, string expectedId, string digest)
        {
            const uint read = 0x80000000, delete = 0x10000, openReparsePoint = 0x200000;
            const int fileDispositionInfo = 4;
            using var handle = CreateFileW(path, read | delete, FileShare.Read, IntPtr.Zero,
                FileMode.Open, openReparsePoint, IntPtr.Zero);
            if (handle.IsInvalid) throw new Win32Exception(Marshal.GetLastWin32Error());
            if (Identity(handle) != expectedId) return false;
            using var file = new FileStream(handle, FileAccess.Read);
            using var sha = SHA256.Create();
            if (!Convert.ToHexString(sha.ComputeHash(file)).Equals(digest, StringComparison.OrdinalIgnoreCase))
                return false;
            byte remove = 1;
            if (!SetFileInformationByHandle(handle, fileDispositionInfo, ref remove, sizeof(byte)))
                throw new Win32Exception(Marshal.GetLastWin32Error());
            return true;
        }
    }
}
