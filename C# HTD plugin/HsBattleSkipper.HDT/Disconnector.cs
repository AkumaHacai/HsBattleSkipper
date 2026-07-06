using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Security.Principal;

using HsBattleSkipper.HDT.Native;

namespace HsBattleSkipper.HDT
{
    /// <summary>
    /// Closes the game's TCP connections via SetTcpEntry so the client
    /// reconnects and fast-forwards the battle.
    ///
    /// Loopback connections are closed on purpose: with a local proxy/VPN
    /// the game's server connection goes through 127.0.0.1.
    /// </summary>
    public static class Disconnector
    {
        public const string GameProcessName = "Hearthstone";

        public static bool IsElevated()
        {
            using (var identity = WindowsIdentity.GetCurrent())
                return new WindowsPrincipal(identity).IsInRole(WindowsBuiltInRole.Administrator);
        }

        private static HashSet<uint> GamePids()
        {
            var pids = new HashSet<uint>();
            foreach (var process in Process.GetProcessesByName(GameProcessName))
                pids.Add((uint)process.Id);
            return pids;
        }

        private static List<Iphlpapi.MIB_TCPROW_OWNER_PID> EstablishedRows()
        {
            var pids = GamePids();
            var result = new List<Iphlpapi.MIB_TCPROW_OWNER_PID>();
            if (pids.Count == 0)
                return result;
            foreach (var row in Iphlpapi.GetAllTcpRows())
            {
                if (pids.Contains(row.owningPid) && row.state == Iphlpapi.MIB_TCP_STATE_ESTAB)
                    result.Add(row);
            }
            return result;
        }

        public static bool GameIsRunning() => GamePids().Count > 0;

        public static int CountEstablished() => EstablishedRows().Count;

        /// <summary>Close every established connection of the game. Returns how many were closed.</summary>
        public static int CloseAll()
        {
            int closed = 0;
            foreach (var row in EstablishedRows())
            {
                var tcpRow = new Iphlpapi.MIB_TCPROW
                {
                    state = Iphlpapi.MIB_TCP_STATE_DELETE_TCB,
                    localAddr = row.localAddr,
                    localPort = row.localPort,
                    remoteAddr = row.remoteAddr,
                    remotePort = row.remotePort,
                };
                uint ret = Iphlpapi.SetTcpEntry(ref tcpRow);
                if (ret == Iphlpapi.NO_ERROR)
                    closed++;
                else if (ret == Iphlpapi.ERROR_ACCESS_DENIED || ret == 317)
                    // 317 = message-not-found; SetTcpEntry reports missing elevation this way on some systems
                    throw new UnauthorizedAccessException("Запустите HDT от имени администратора");
            }
            return closed;
        }
    }
}
