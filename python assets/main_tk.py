"""Legacy tkinter GUI (no dependencies beyond psutil).

Kept as a fallback for systems without PySide6; the main app is the
overlay in main.py.
"""

import sys
import threading
import tkinter as tk
from tkinter import messagebox

import psutil

import disconnect
import elevation

BG = "#1c1c1c"
BG_LIGHT = "#303030"
FG = "#fbfbfb"
ACCENT = "#6a9955"
ERROR = "#d16969"

GAME_PROCESS = "Hearthstone.exe"


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.busy = False

        root.title("HS Battle Skipper")
        root.geometry("320x230")
        root.attributes("-topmost", True)
        root.resizable(width=False, height=False)
        root.wm_attributes("-alpha", 0.92)
        root.configure(bg=BG)

        frame = tk.Frame(root, padx=16, pady=12, bg=BG)
        frame.pack(expand=True, fill="both")

        tk.Label(
            frame, text="Hearthstone Battle Skipper", bg=BG, fg=FG,
            font=("Segoe UI", 11, "bold"),
        ).pack(pady=(0, 8))

        self.skip_btn = tk.Button(
            frame, text="Skip Battle", command=self.on_skip,
            bg=BG_LIGHT, fg=FG, activebackground="#404040", activeforeground=FG,
            font=("Segoe UI", 12, "bold"), height=2,
        )
        self.skip_btn.pack(fill="x", pady=4)

        method_row = tk.Frame(frame, bg=BG)
        method_row.pack(fill="x", pady=4)
        self.method = tk.StringVar(value="tcp")
        for text, value in (("Close TCP (recommended)", "tcp"), ("Firewall block", "fw")):
            tk.Radiobutton(
                method_row, text=text, variable=self.method, value=value,
                bg=BG, fg=FG, selectcolor=BG_LIGHT,
                activebackground=BG, activeforeground=FG,
            ).pack(anchor="w")

        duration_row = tk.Frame(frame, bg=BG)
        duration_row.pack(fill="x", pady=2)
        tk.Label(duration_row, text="Firewall block seconds:", bg=BG, fg=FG).pack(side="left")
        self.duration = tk.Spinbox(
            duration_row, from_=2, to=10, width=4,
            bg=BG_LIGHT, fg=FG, insertbackground=FG, buttonbackground=BG_LIGHT,
        )
        self.duration.delete(0, "end")
        self.duration.insert(0, "4")
        self.duration.pack(side="right")

        self.exit_btn = tk.Button(
            frame, text="Exit Game", command=self.on_exit_game,
            bg=BG_LIGHT, fg=FG, activebackground="#404040", activeforeground=FG,
        )
        self.exit_btn.pack(fill="x", pady=4)

        self.status = tk.Label(frame, text="Ready", bg=BG, fg=FG, anchor="w")
        self.status.pack(fill="x", pady=(6, 0))

    def set_status(self, text: str, color: str = FG) -> None:
        self.root.after(0, lambda: self.status.config(text=text, fg=color))

    def set_busy(self, busy: bool) -> None:
        self.busy = busy
        state = "disabled" if busy else "normal"
        self.root.after(0, lambda: self.skip_btn.config(state=state))

    def on_skip(self) -> None:
        if self.busy:
            return
        self.set_busy(True)
        threading.Thread(target=self._skip_worker, daemon=True).start()

    def _skip_worker(self) -> None:
        try:
            if self.method.get() == "tcp":
                self.set_status("Closing game connections…")
                closed, errors = disconnect.skip_battle(GAME_PROCESS)
                if closed:
                    self.set_status(f"Closed {closed} connection(s) — reconnecting", ACCENT)
                else:
                    self.set_status(errors[0] if errors else "Nothing to close", ERROR)
            else:
                import firewall

                seconds = float(self.duration.get())
                self.set_status(f"Blocking traffic for {seconds:.0f}s…")
                firewall.skip_battle(seconds, GAME_PROCESS)
                self.set_status("Firewall rule removed — reconnecting", ACCENT)
        except Exception as exc:  # surfaced to the user, never crash the GUI
            self.set_status(str(exc), ERROR)
        finally:
            self.set_busy(False)

    def on_exit_game(self) -> None:
        killed = 0
        for proc in psutil.process_iter(["name"]):
            if (proc.info["name"] or "").lower() == GAME_PROCESS.lower():
                try:
                    proc.kill()
                    killed += 1
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    pass
        self.set_status(f"Killed {killed} process(es)" if killed else "Game is not running")


def main() -> None:
    if not elevation.is_admin():
        if elevation.relaunch_as_admin():
            sys.exit(0)
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "HS Battle Skipper",
            "Administrator rights are required to close the game's connections.\n"
            "Please run as administrator.",
        )
        sys.exit(1)

    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
