"""Hearthstone Battle Skipper — overlay edition (PySide6).

A Hearthstone-style circular button floats on top of the game. Left click
skips the current Battlegrounds battle: the game's TCP connections are
closed, the spinner runs until the client reconnects, then a checkmark is
shown. Right click opens a menu with a settings dialog (language, button
size, hover hint, skip method).

The battle outcome is computed server-side, so dropping the connection only
skips watching the animation.
"""

import json
import sys
import threading
import time
from pathlib import Path

import psutil
from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog,
                               QDialogButtonBox, QFormLayout, QMenu,
                               QMessageBox, QSpinBox)

import disconnect
import elevation
import i18n
from overlay_button import ParchmentTooltip, SkipButton

GAME_PROCESS = "Hearthstone.exe"
SETTINGS_PATH = Path.home() / ".hsbattleskipper.json"
RECONNECT_TIMEOUT = 20.0  # seconds to wait for the game to reconnect

MIN_SIZE = 90
MAX_SIZE = 260
DEFAULT_SIZE = 160

DARK_QSS = """
QDialog { background: #1c1c1c; }
QLabel, QCheckBox { color: #fbfbfb; }
QComboBox, QSpinBox { background: #303030; color: #fbfbfb; border: 1px solid #4a4a4a;
                      padding: 3px; }
QPushButton { background: #303030; color: #fbfbfb; border: 1px solid #4a4a4a;
              padding: 5px 14px; }
QPushButton:hover { background: #404040; }
"""


class OverlayButton(SkipButton):
    """SkipButton + right-click menu and an error state (no checkmark)."""

    def __init__(self, *args, menu_builder=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._menu_builder = menu_builder

    def fail(self):
        """Abort the loading animation without showing the checkmark."""
        self._spin_timer.stop()
        self._mode = "idle"
        self.update()

    @property
    def busy(self) -> bool:
        return self._mode != "idle"

    def contextMenuEvent(self, event):
        if self._menu_builder is not None:
            self._menu_builder().exec(event.globalPos())


class SettingsDialog(QDialog):
    def __init__(self, controller):
        super().__init__(None)
        t = controller.t
        self.setWindowTitle(t("settings_title"))
        self.setStyleSheet(DARK_QSS)
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)

        form = QFormLayout(self)

        self.language = QComboBox()
        for code in i18n.available_languages():
            self.language.addItem(i18n.LANGUAGE_NAMES[code], code)
        idx = self.language.findData(controller.language)
        self.language.setCurrentIndex(max(0, idx))
        form.addRow(t("settings_language"), self.language)

        self.size = QSpinBox()
        self.size.setRange(MIN_SIZE, MAX_SIZE)
        self.size.setSingleStep(10)
        self.size.setValue(controller.size)
        form.addRow(t("settings_size"), self.size)

        self.show_tooltip = QCheckBox(t("settings_show_tooltip"))
        self.show_tooltip.setChecked(controller.show_tooltip)
        form.addRow(self.show_tooltip)

        self.use_firewall = QCheckBox(t("settings_method_firewall"))
        self.use_firewall.setChecked(controller.use_firewall)
        form.addRow(self.use_firewall)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText(t("settings_save"))
        buttons.button(QDialogButtonBox.Cancel).setText(t("settings_cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def values(self) -> dict:
        return {
            "language": self.language.currentData(),
            "size": self.size.value(),
            "show_tooltip": self.show_tooltip.isChecked(),
            "use_firewall": self.use_firewall.isChecked(),
        }


class App(QObject):
    skip_finished = Signal(bool, str)  # (ok, error message)

    def __init__(self):
        super().__init__()
        self.settings = self._load_settings()
        self.language = self.settings.get("language") or i18n.detect_language()
        self.size = int(self.settings.get("size", DEFAULT_SIZE))
        self.show_tooltip = bool(self.settings.get("show_tooltip", True))
        self.use_firewall = bool(self.settings.get("use_firewall", False))
        self.t = i18n.Translator(self.language)

        self.button = None
        self._error_tip = None
        self.skip_finished.connect(self.on_skip_finished)
        self._create_button()

        QApplication.instance().aboutToQuit.connect(self._save_settings)

    # ---------- button lifecycle ----------
    def _create_button(self) -> None:
        pos = self._current_pos()
        self.button = OverlayButton(
            size=self.size,
            glow="#45d5ff",
            tooltip=self.t("tooltip"),
            menu_builder=self._build_menu,
        )
        self.button.tooltip_enabled = self.show_tooltip
        self.button.clicked.connect(self.on_skip)
        self.button.move(*pos)
        self.button.show()

    def _current_pos(self) -> tuple[int, int]:
        if self.button is not None:
            return self.button.x(), self.button.y()
        pos = self.settings.get("pos")
        if isinstance(pos, list) and len(pos) == 2:
            return int(pos[0]), int(pos[1])
        screen = QApplication.primaryScreen().availableGeometry()
        return (screen.right() - self.size - 40, screen.bottom() - self.size - 120)

    def _rebuild_button(self) -> None:
        old = self.button
        self.button = None
        self._create_button()
        if old is not None:
            old.close()

    # ---------- settings ----------
    def _load_settings(self) -> dict:
        try:
            return json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _save_settings(self) -> None:
        self.settings.update({
            "pos": [self.button.x(), self.button.y()],
            "language": self.language,
            "size": self.size,
            "show_tooltip": self.show_tooltip,
            "use_firewall": self.use_firewall,
        })
        try:
            SETTINGS_PATH.write_text(
                json.dumps(self.settings, indent=2), encoding="utf-8"
            )
        except OSError:
            pass

    def open_settings(self) -> None:
        dialog = SettingsDialog(self)
        if dialog.exec() != QDialog.Accepted:
            return
        values = dialog.values()
        self.language = values["language"]
        self.t.set_language(self.language)
        self.show_tooltip = values["show_tooltip"]
        self.use_firewall = values["use_firewall"]

        size_changed = values["size"] != self.size
        self.size = values["size"]
        if size_changed:
            self._rebuild_button()  # geometry is set at construction
        else:
            self.button.tooltip_enabled = self.show_tooltip
            self.button.set_tooltip(self.t("tooltip"))
        self._save_settings()

    # ---------- menu ----------
    def _build_menu(self) -> QMenu:
        menu = QMenu(self.button)

        skip = QAction(self.t("menu_skip"), menu)
        skip.triggered.connect(self.on_skip)
        skip.setEnabled(not self.button.busy)
        menu.addAction(skip)

        settings = QAction(self.t("menu_settings"), menu)
        settings.triggered.connect(self.open_settings)
        menu.addAction(settings)

        menu.addSeparator()

        kill = QAction(self.t("menu_exit_game"), menu)
        kill.triggered.connect(self.on_exit_game)
        menu.addAction(kill)

        quit_action = QAction(self.t("menu_quit"), menu)
        quit_action.triggered.connect(QApplication.instance().quit)
        menu.addAction(quit_action)

        return menu

    # ---------- skip ----------
    def on_skip(self) -> None:
        if self.button.busy:
            return
        self.button.start_loading()
        threading.Thread(target=self._skip_worker, daemon=True).start()

    def _skip_worker(self) -> None:
        try:
            if self.use_firewall:
                import firewall

                firewall.skip_battle(4.0, GAME_PROCESS)
                self.skip_finished.emit(True, "")
                return

            closed, errors = disconnect.skip_battle(GAME_PROCESS)
            if not closed:
                key = "err_not_running" if not disconnect.find_pids(GAME_PROCESS) \
                    else "err_no_connections"
                self.skip_finished.emit(False, self.t(key))
                return

            # Spin until the client re-establishes a connection.
            deadline = time.monotonic() + RECONNECT_TIMEOUT
            while time.monotonic() < deadline:
                time.sleep(0.5)
                if disconnect.list_connections(GAME_PROCESS):
                    break
            self.skip_finished.emit(True, "")
        except Exception as exc:  # surfaced on the overlay, never crash the UI
            self.skip_finished.emit(False, str(exc))

    def on_skip_finished(self, ok: bool, message: str) -> None:
        if ok:
            self.button.finish()
        else:
            self.button.fail()
            self._show_error(message)

    def _show_error(self, message: str) -> None:
        if self._error_tip is not None:
            self._error_tip.hide()
        tip = ParchmentTooltip(f"⚠ {message}", scale=self.size / 160.0)
        g = self.button.geometry()
        tip.move(g.right() + 8, g.center().y() - tip.height() // 2)
        tip.show()
        self._error_tip = tip
        QTimer.singleShot(4000, tip.hide)

    # ---------- misc ----------
    def on_exit_game(self) -> None:
        for proc in psutil.process_iter(["name"]):
            if (proc.info["name"] or "").lower() == GAME_PROCESS.lower():
                try:
                    proc.kill()
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    pass


def main() -> None:
    if not elevation.is_admin():
        if elevation.relaunch_as_admin():
            sys.exit(0)
        app = QApplication(sys.argv)
        t = i18n.Translator()
        QMessageBox.critical(None, "HS Battle Skipper", t("err_need_admin"))
        sys.exit(1)

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    controller = App()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
