"""UAC elevation helpers: SetTcpEntry and netsh both require admin rights."""

import ctypes
import sys


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


def relaunch_as_admin() -> bool:
    """Restart the current program elevated via a UAC prompt.

    Returns True if the elevated process was launched (caller should exit).
    """
    params = " ".join(f'"{arg}"' for arg in sys.argv[1:])
    if getattr(sys, "frozen", False):
        executable = sys.executable
    else:
        executable = sys.executable
        params = f'"{sys.argv[0]}" {params}'.strip()
    ret = ctypes.windll.shell32.ShellExecuteW(None, "runas", executable, params, None, 1)
    return ret > 32
