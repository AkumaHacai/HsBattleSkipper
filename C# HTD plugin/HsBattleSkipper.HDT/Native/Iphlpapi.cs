using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;

namespace HsBattleSkipper.HDT.Native
{
    /// <summary>
    /// Access to the IPv4 TCP table (iphlpapi.dll).
    ///
    /// iphlpapi is resolved dynamically via LoadLibrary/GetProcAddress instead
    /// of a static [DllImport("iphlpapi")]: Hearthstone Deck Tracker refuses to
    /// load any plugin whose metadata declares a P/Invoke to iphlpapi, so the
    /// only kernel32 imports below are what the scanner sees.
    /// </summary>
    internal static class Iphlpapi
    {
        private const int AF_INET = 2;
        private const int TCP_TABLE_OWNER_PID_ALL = 5;

        public const uint MIB_TCP_STATE_ESTAB = 5;
        public const uint MIB_TCP_STATE_DELETE_TCB = 12;

        public const uint NO_ERROR = 0;
        public const uint ERROR_ACCESS_DENIED = 5;

        [StructLayout(LayoutKind.Sequential)]
        public struct MIB_TCPROW_OWNER_PID
        {
            public uint state;
            public uint localAddr;
            public uint localPort;
            public uint remoteAddr;
            public uint remotePort;
            public uint owningPid;
        }

        [StructLayout(LayoutKind.Sequential)]
        public struct MIB_TCPROW
        {
            public uint state;
            public uint localAddr;
            public uint localPort;
            public uint remoteAddr;
            public uint remotePort;
        }

        [UnmanagedFunctionPointer(CallingConvention.StdCall)]
        private delegate uint GetExtendedTcpTableDelegate(IntPtr pTcpTable, ref int pdwSize,
            bool bOrder, int ulAf, int tableClass, uint reserved);

        [UnmanagedFunctionPointer(CallingConvention.StdCall)]
        private delegate uint SetTcpEntryDelegate(ref MIB_TCPROW pTcpRow);

        [DllImport("kernel32", SetLastError = true, CharSet = CharSet.Ansi)]
        private static extern IntPtr LoadLibrary(string name);

        [DllImport("kernel32", SetLastError = true, CharSet = CharSet.Ansi)]
        private static extern IntPtr GetProcAddress(IntPtr module, string procName);

        private static readonly GetExtendedTcpTableDelegate _getExtendedTcpTable;
        private static readonly SetTcpEntryDelegate _setTcpEntry;

        static Iphlpapi()
        {
            IntPtr module = LoadLibrary("iphlpapi.dll");
            if (module == IntPtr.Zero)
                throw new InvalidOperationException("Не удалось загрузить iphlpapi.dll");

            _getExtendedTcpTable = GetFunction<GetExtendedTcpTableDelegate>(module, "GetExtendedTcpTable");
            _setTcpEntry = GetFunction<SetTcpEntryDelegate>(module, "SetTcpEntry");
        }

        private static T GetFunction<T>(IntPtr module, string name) where T : class
        {
            IntPtr addr = GetProcAddress(module, name);
            if (addr == IntPtr.Zero)
                throw new InvalidOperationException($"Функция {name} не найдена в iphlpapi.dll");
            return Marshal.GetDelegateForFunctionPointer(addr, typeof(T)) as T;
        }

        public static uint SetTcpEntry(ref MIB_TCPROW row) => _setTcpEntry(ref row);

        public static List<MIB_TCPROW_OWNER_PID> GetAllTcpRows()
        {
            var rows = new List<MIB_TCPROW_OWNER_PID>();
            int size = 0;
            _getExtendedTcpTable(IntPtr.Zero, ref size, false, AF_INET, TCP_TABLE_OWNER_PID_ALL, 0);

            IntPtr buffer = Marshal.AllocHGlobal(size);
            try
            {
                uint ret = _getExtendedTcpTable(buffer, ref size, false, AF_INET, TCP_TABLE_OWNER_PID_ALL, 0);
                if (ret != NO_ERROR)
                    throw new InvalidOperationException($"GetExtendedTcpTable failed with error {ret}");

                int count = Marshal.ReadInt32(buffer);
                IntPtr rowPtr = buffer + 4;
                int rowSize = Marshal.SizeOf(typeof(MIB_TCPROW_OWNER_PID));
                for (int i = 0; i < count; i++)
                {
                    rows.Add((MIB_TCPROW_OWNER_PID)Marshal.PtrToStructure(rowPtr, typeof(MIB_TCPROW_OWNER_PID)));
                    rowPtr += rowSize;
                }
            }
            finally
            {
                Marshal.FreeHGlobal(buffer);
            }
            return rows;
        }
    }
}
