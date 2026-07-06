"""Fallback skip method: temporary Windows Firewall outbound block.

Kept as a backup for setups where SetTcpEntry does not work. Unlike the
original implementation, the rule is guaranteed to be removed: try/finally
around the wait, an atexit hook, and a stale-rule cleanup on startup.
"""

import atexit
import subprocess
import time

import psutil

RULE_NAME = "HsBattleSkipper_block"
CREATE_NO_WINDOW = 0x08000000


def _netsh(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["netsh", "advfirewall", "firewall", *args],
        capture_output=True,
        text=True,
        creationflags=CREATE_NO_WINDOW,
    )


def find_game_path(process_name: str = "Hearthstone.exe") -> str | None:
    for proc in psutil.process_iter(["name"]):
        if (proc.info["name"] or "").lower() == process_name.lower():
            try:
                return proc.exe()
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                continue
    return None


def remove_rule() -> None:
    """Delete the block rule; safe to call even if the rule does not exist."""
    _netsh("delete", "rule", f"name={RULE_NAME}")


def add_rule(program_path: str) -> None:
    result = _netsh(
        "add", "rule",
        f"name={RULE_NAME}",
        "dir=out",
        "action=block",
        f"program={program_path}",
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"netsh failed (run as administrator?): {result.stdout.strip() or result.stderr.strip()}"
        )


def skip_battle(duration: float = 4.0, process_name: str = "Hearthstone.exe") -> None:
    """Block the game's outbound traffic for `duration` seconds."""
    path = find_game_path(process_name)
    if path is None:
        raise RuntimeError(f"{process_name} is not running")
    add_rule(path)
    try:
        time.sleep(duration)
    finally:
        remove_rule()


# Never leave the game blocked: clean up on interpreter exit and remove any
# rule left behind by a previous crashed run.
atexit.register(remove_rule)
remove_rule()
