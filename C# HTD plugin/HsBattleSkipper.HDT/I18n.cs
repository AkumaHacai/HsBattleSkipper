using System.Collections.Generic;
using System.Globalization;

namespace HsBattleSkipper.HDT
{
    /// <summary>
    /// Localization for the plugin UI (English, Russian, Chinese).
    /// The default language follows the system UI culture, falling back to English.
    /// </summary>
    public static class I18n
    {
        public const string Default = "en";

        public static readonly Dictionary<string, string> LanguageNames =
            new Dictionary<string, string>
            {
                { "en", "English" },
                { "ru", "Русский" },
                { "zh", "中文" },
            };

        private static readonly Dictionary<string, Dictionary<string, string>> Strings =
            new Dictionary<string, Dictionary<string, string>>
        {
            ["en"] = new Dictionary<string, string>
            {
                ["tooltip"] = "Skip the battle: the connection to the server is dropped, the client reconnects and returns straight to the tavern. Right click for the menu.",
                ["admin_warning"] = "Administrator rights required: restart HDT as administrator, otherwise the skip will not work.",
                ["hdt_menu"] = "Battle Skipper",
                ["hdt_always_show"] = "Always show button",
                ["menu_skip"] = "Skip Battle",
                ["menu_settings"] = "Settings…",
                ["menu_exit_game"] = "Close Hearthstone",
                ["settings_title"] = "Settings",
                ["settings_language"] = "Language",
                ["settings_size"] = "Button size",
                ["settings_show_tooltip"] = "Show hint on hover",
                ["settings_save"] = "Save",
                ["settings_cancel"] = "Cancel",
                ["err_not_running"] = "Hearthstone is not running",
                ["err_no_connections"] = "The game has no active connections",
                ["err_need_admin"] = "Run HDT as administrator",
            },
            ["ru"] = new Dictionary<string, string>
            {
                ["tooltip"] = "Пропустить бой: соединение с сервером разрывается, клиент переподключается и сразу возвращается в таверну. Правый клик — меню.",
                ["admin_warning"] = "Нужны права администратора: перезапустите HDT от имени администратора, иначе пропуск не сработает.",
                ["hdt_menu"] = "Battle Skipper",
                ["hdt_always_show"] = "Показывать кнопку всегда",
                ["menu_skip"] = "Пропустить бой",
                ["menu_settings"] = "Настройки…",
                ["menu_exit_game"] = "Закрыть Hearthstone",
                ["settings_title"] = "Настройки",
                ["settings_language"] = "Язык",
                ["settings_size"] = "Размер кнопки",
                ["settings_show_tooltip"] = "Показывать подсказку при наведении",
                ["settings_save"] = "Сохранить",
                ["settings_cancel"] = "Отмена",
                ["err_not_running"] = "Hearthstone не запущен",
                ["err_no_connections"] = "У игры нет активных соединений",
                ["err_need_admin"] = "Запустите HDT от имени администратора",
            },
            ["zh"] = new Dictionary<string, string>
            {
                ["tooltip"] = "跳过战斗：断开与服务器的连接，客户端会重新连接并直接返回酒馆。右键单击打开菜单。",
                ["admin_warning"] = "需要管理员权限：请以管理员身份重启 HDT，否则跳过功能无法使用。",
                ["hdt_menu"] = "战斗跳过器",
                ["hdt_always_show"] = "始终显示按钮",
                ["menu_skip"] = "跳过战斗",
                ["menu_settings"] = "设置…",
                ["menu_exit_game"] = "关闭炉石传说",
                ["settings_title"] = "设置",
                ["settings_language"] = "语言",
                ["settings_size"] = "按钮大小",
                ["settings_show_tooltip"] = "悬停时显示提示",
                ["settings_save"] = "保存",
                ["settings_cancel"] = "取消",
                ["err_not_running"] = "炉石传说未运行",
                ["err_no_connections"] = "游戏没有活动的连接",
                ["err_need_admin"] = "请以管理员身份运行 HDT",
            },
        };

        public static IEnumerable<string> AvailableLanguages() => Strings.Keys;

        public static string DetectLanguage()
        {
            string code = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName.ToLowerInvariant();
            if (code == "ru") return "ru";
            if (code == "zh") return "zh";
            return Default;
        }

        public class Translator
        {
            public string Language { get; private set; }

            public Translator(string language)
            {
                SetLanguage(language);
            }

            public void SetLanguage(string language)
            {
                Language = Strings.ContainsKey(language ?? "") ? language : DetectLanguage();
            }

            public string this[string key]
            {
                get
                {
                    if (Strings.TryGetValue(Language, out var table) && table.TryGetValue(key, out var value))
                        return value;
                    return Strings[Default].TryGetValue(key, out var fallback) ? fallback : key;
                }
            }
        }
    }
}
