"""Close TCP connections of a process via WinAPI (iphlpapi.dll).

This is the "surgical" disconnect method: instead of firewalling the whole
process, we find its established TCP connections and delete them with
SetTcpEntry (the same technique TCPView and HDT-Reconnector use).

Listing connections works without elevation; closing them (SetTcpEntry)
requires administrator rights.
"""

import ctypes
import socket
import struct
import sys
from ctypes import wintypes

import psutil

AF_INET = 2
TCP_TABLE_OWNER_PID_ALL = 5

MIB_TCP_STATE_ESTAB = 5
MIB_TCP_STATE_DELETE_TCB = 12

NO_ERROR = 0
ERROR_ACCESS_DENIED = 5
ERROR_INVALID_PARAMETER = 87
ERROR_INSUFFICIENT_BUFFER = 122

HS_PROCESS_NAME = "Hearthstone.exe"

_iphlpapi = ctypes.WinDLL("iphlpapi")


class MIB_TCPROW_OWNER_PID(ctypes.Structure):
    _fields_ = [
        ("dwState", wintypes.DWORD),
        ("dwLocalAddr", wintypes.DWORD),
        ("dwLocalPort", wintypes.DWORD),
        ("dwRemoteAddr", wintypes.DWORD),
        ("dwRemotePort", wintypes.DWORD),
        ("dwOwningPid", wintypes.DWORD),
    ]


class MIB_TCPROW(ctypes.Structure):
    _fields_ = [
        ("dwState", wintypes.DWORD),
        ("dwLocalAddr", wintypes.DWORD),
        ("dwLocalPort", wintypes.DWORD),
        ("dwRemoteAddr", wintypes.DWORD),
        ("dwRemotePort", wintypes.DWORD),
    ]


def _addr_str(dw_addr: int) -> str:
    # dwAddr holds the IPv4 address in network byte order; "<L" restores
    # the original in-memory bytes for inet_ntoa.
    return socket.inet_ntoa(struct.pack("<L", dw_addr))


def _port(dw_port: int) -> int:
    return socket.ntohs(dw_port & 0xFFFF)


def get_tcp_rows() -> list[MIB_TCPROW_OWNER_PID]:
    """Return all IPv4 TCP connections on the machine with owning PIDs."""
    size = wintypes.DWORD(0)
    _iphlpapi.GetExtendedTcpTable(
        None, ctypes.byref(size), False, AF_INET, TCP_TABLE_OWNER_PID_ALL, 0
    )
    buf = ctypes.create_string_buffer(size.value)
    ret = _iphlpapi.GetExtendedTcpTable(
        buf, ctypes.byref(size), False, AF_INET, TCP_TABLE_OWNER_PID_ALL, 0
    )
    if ret != NO_ERROR:
        raise OSError(f"GetExtendedTcpTable failed with error {ret}")

    count = struct.unpack_from("<L", buf, 0)[0]
    rows = []
    offset = ctypes.sizeof(wintypes.DWORD)
    row_size = ctypes.sizeof(MIB_TCPROW_OWNER_PID)
    for i in range(count):
        rows.append(MIB_TCPROW_OWNER_PID.from_buffer_copy(buf, offset + i * row_size))
    return rows


def find_pids(process_name: str = HS_PROCESS_NAME) -> set[int]:
    pids = set()
    for proc in psutil.process_iter(["name"]):
        if (proc.info["name"] or "").lower() == process_name.lower():
            pids.add(proc.pid)
    return pids


def list_connections(process_name: str = HS_PROCESS_NAME) -> list[MIB_TCPROW_OWNER_PID]:
    """Established IPv4 connections owned by the process.

    Loopback connections are included on purpose: with a local proxy/VPN
    the game's server connection goes through 127.0.0.1 and must be closed
    just like a direct one.
    """
    pids = find_pids(process_name)
    if not pids:
        return []
    return [
        row
        for row in get_tcp_rows()
        if row.dwOwningPid in pids and row.dwState == MIB_TCP_STATE_ESTAB
    ]


def close_connection(row: MIB_TCPROW_OWNER_PID) -> int:
    """Delete a single TCP connection. Returns the WinAPI error code (0 = ok)."""
    tcp_row = MIB_TCPROW(
        dwState=MIB_TCP_STATE_DELETE_TCB,
        dwLocalAddr=row.dwLocalAddr,
        dwLocalPort=row.dwLocalPort,
        dwRemoteAddr=row.dwRemoteAddr,
        dwRemotePort=row.dwRemotePort,
    )
    return _iphlpapi.SetTcpEntry(ctypes.byref(tcp_row))


def skip_battle(process_name: str = HS_PROCESS_NAME) -> tuple[int, list[str]]:
    """Close every established connection of the game.

    Returns (closed_count, errors). The game notices the dead socket,
    reconnects and fast-forwards the battle.
    """
    connections = list_connections(process_name)
    if not connections:
        return 0, [f"{process_name} is not running or has no active connections"]

    closed = 0
    errors = []
    for row in connections:
        target = f"{_addr_str(row.dwRemoteAddr)}:{_port(row.dwRemotePort)}"
        ret = close_connection(row)
        if ret == NO_ERROR:
            closed += 1
        elif ret == ERROR_ACCESS_DENIED:
            errors.append(f"{target}: access denied — run as administrator")
        elif ret == ERROR_INVALID_PARAMETER:
            errors.append(f"{target}: invalid parameter (connection already gone?)")
        else:
            errors.append(f"{target}: WinAPI error {ret}")
    return closed, errors


if __name__ == "__main__":
    # Manual testing:  python disconnect.py list [name.exe]
    #                  python disconnect.py close [name.exe]
    action = sys.argv[1] if len(sys.argv) > 1 else "list"
    name = sys.argv[2] if len(sys.argv) > 2 else HS_PROCESS_NAME

    if action == "list":
        rows = list_connections(name)
        if not rows:
            print(f"No established connections for {name}")
        for r in rows:
            print(
                f"pid {r.dwOwningPid}: {_addr_str(r.dwLocalAddr)}:{_port(r.dwLocalPort)}"
                f" -> {_addr_str(r.dwRemoteAddr)}:{_port(r.dwRemotePort)}"
            )
    elif action == "close":
        n, errs = skip_battle(name)
        print(f"Closed {n} connection(s)")
        for e in errs:
            print("ERROR:", e)
    else:
        print(f"Unknown action: {action}")
