"""Localization for HS Battle Skipper (English, Russian, Chinese).

The default language follows the system locale, falling back to English.
"""

import locale

DEFAULT = "en"

# Display names shown in the language selector.
LANGUAGE_NAMES = {
    "en": "English",
    "ru": "Русский",
    "zh": "中文",
}

_STRINGS = {
    "en": {
        "tooltip": ("Skip the battle: the connection to the server is dropped, "
                    "the client reconnects and returns straight to the tavern. "
                    "Right click for the menu."),
        "menu_skip": "Skip Battle",
        "menu_method_firewall": "Method: firewall (fallback)",
        "menu_exit_game": "Close Hearthstone",
        "menu_settings": "Settings…",
        "menu_quit": "Quit",
        "settings_title": "Settings",
        "settings_language": "Language",
        "settings_size": "Button size",
        "settings_show_tooltip": "Show hint on hover",
        "settings_method_firewall": "Use firewall method (fallback)",
        "settings_save": "Save",
        "settings_cancel": "Cancel",
        "err_not_running": "Hearthstone is not running",
        "err_no_connections": "The game has no active connections",
        "err_need_admin": ("Administrator rights are required to close the "
                           "game's connections.\nPlease run as administrator."),
    },
    "ru": {
        "tooltip": ("Пропустить бой: соединение с сервером разрывается, клиент "
                    "переподключается и сразу возвращается в таверну. "
                    "Правый клик — меню."),
        "menu_skip": "Пропустить бой",
        "menu_method_firewall": "Метод: файервол (запасной)",
        "menu_exit_game": "Закрыть Hearthstone",
        "menu_settings": "Настройки…",
        "menu_quit": "Выход",
        "settings_title": "Настройки",
        "settings_language": "Язык",
        "settings_size": "Размер кнопки",
        "settings_show_tooltip": "Показывать подсказку при наведении",
        "settings_method_firewall": "Метод файервол (запасной)",
        "settings_save": "Сохранить",
        "settings_cancel": "Отмена",
        "err_not_running": "Hearthstone не запущен",
        "err_no_connections": "У игры нет активных соединений",
        "err_need_admin": ("Нужны права администратора, чтобы закрывать "
                           "соединения игры.\nЗапустите программу от имени "
                           "администратора."),
    },
    "zh": {
        "tooltip": "跳过战斗：断开与服务器的连接，客户端会重新连接并直接返回酒馆。右键单击打开菜单。",
        "menu_skip": "跳过战斗",
        "menu_method_firewall": "方式：防火墙（备用）",
        "menu_exit_game": "关闭炉石传说",
        "menu_settings": "设置…",
        "menu_quit": "退出",
        "settings_title": "设置",
        "settings_language": "语言",
        "settings_size": "按钮大小",
        "settings_show_tooltip": "悬停时显示提示",
        "settings_method_firewall": "使用防火墙方式（备用）",
        "settings_save": "保存",
        "settings_cancel": "取消",
        "err_not_running": "炉石传说未运行",
        "err_no_connections": "游戏没有活动的连接",
        "err_need_admin": "关闭游戏连接需要管理员权限。\n请以管理员身份运行。",
    },
}


def available_languages() -> list[str]:
    return list(_STRINGS.keys())


def detect_language() -> str:
    """Best-effort system language, one of en/ru/zh."""
    try:
        code = (locale.getdefaultlocale()[0] or "").lower()
    except (ValueError, TypeError):
        code = ""
    if code.startswith("ru"):
        return "ru"
    if code.startswith("zh"):
        return "zh"
    return DEFAULT


class Translator:
    def __init__(self, language: str | None = None):
        self.language = language if language in _STRINGS else detect_language()

    def set_language(self, language: str) -> None:
        if language in _STRINGS:
            self.language = language

    def __call__(self, key: str) -> str:
        return _STRINGS.get(self.language, _STRINGS[DEFAULT]).get(
            key, _STRINGS[DEFAULT].get(key, key)
        )
