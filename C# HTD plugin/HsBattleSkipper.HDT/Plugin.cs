using System;
using System.Diagnostics;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;

using MahApps.Metro.Controls;

using Hearthstone_Deck_Tracker;
using Hearthstone_Deck_Tracker.Plugins;
using Hearthstone_Deck_Tracker.Utility.Logging;

namespace HsBattleSkipper.HDT
{
    public class SkipperPlugin : IPlugin
    {
        public string Name => "HS Battle Skipper";

        public string Description =>
            "Skip Battlegrounds combat with an overlay button: it drops the game's "
            + "connection, the client reconnects and returns straight to the tavern. "
            + "The battle outcome is computed server-side and does not change.\n\n"
            + "Requires running HDT as administrator.\n"
            + "https://github.com/AkumaHacai/HsBattleSkipper";

        // Label of the plugin's button in Options → Tracker → Plugins.
        public string ButtonText => _t != null ? _t["menu_settings"] : "Settings…";

        public string Author => "@Akumanion & @fenomenom1";

        public Version Version => new Version(1, 1, 0);

        public MenuItem MenuItem { get; private set; }

        private const double ReconnectTimeoutSeconds = 20;

        private SkipButtonWindow _button;
        private MenuItem _alwaysShowItem;
        private MenuItem _settingsItem;
        private PluginSettings _settings;
        private I18n.Translator _t;
        private Flyout _settingsFlyout;
        private SettingsPanel _settingsPanel;
        private bool _skipInProgress;

        public void OnLoad()
        {
            _settings = PluginSettings.Load(PluginSettings.DefaultPath);
            _t = new I18n.Translator(_settings.Language ?? I18n.DetectLanguage());
            _settings.Language = _t.Language;

            MenuItem = new MenuItem();
            _alwaysShowItem = new MenuItem { IsCheckable = true, IsChecked = false };
            _settingsItem = new MenuItem();
            _settingsItem.Click += (s, e) => OpenSettings();
            MenuItem.Items.Add(_alwaysShowItem);
            MenuItem.Items.Add(_settingsItem);

            _button = new SkipButtonWindow();
            _button.SkipClicked += OnSkipClicked;
            _button.Dragged += (s, e) => SavePosition();
            _button.SetSize(_settings.Size);
            _button.SetTooltipEnabled(_settings.ShowTooltip);
            RestorePosition();

            CreateSettingsFlyout();
            ApplyLanguage();

            if (!Disconnector.IsElevated())
                Log.Warn("HsBattleSkipper: HDT is not elevated, skip will not work");
        }

        public void OnUnload()
        {
            SavePosition();
            _settings.Save(PluginSettings.DefaultPath);

            if (_settingsFlyout != null && Core.MainWindow != null)
            {
                _settingsFlyout.IsOpen = false;
                Core.MainWindow.Flyouts.Items.Remove(_settingsFlyout);
                _settingsFlyout = null;
            }
            if (_button != null)
            {
                _button.Close();
                _button = null;
            }
        }

        // Called when the plugin's button in Options → Tracker → Plugins is pressed.
        public void OnButtonPress()
        {
            OpenSettings();
        }

        // Called by HDT every ~100ms on the UI thread.
        public void OnUpdate()
        {
            if (_button == null)
                return;

            bool show = _alwaysShowItem.IsChecked
                        || (Core.Game != null
                            && Core.Game.IsRunning
                            && Core.Game.IsBattlegroundsMatch
                            && !Core.Game.IsInMenu);

            if (show && !_button.IsVisible)
                _button.Show();
            else if (!show && _button.IsVisible && !_skipInProgress)
                _button.Hide();
        }

        // ---------- settings (native HDT flyout) ----------
        private void CreateSettingsFlyout()
        {
            _settingsPanel = new SettingsPanel(_t, _settings);
            _settingsPanel.Changed += (s, e) => OnSettingsChanged();

            _settingsFlyout = new Flyout
            {
                Position = Position.Right,
                Content = _settingsPanel,
                Header = _t["settings_title"],
            };
            Core.MainWindow.Flyouts.Items.Add(_settingsFlyout);
        }

        private void OpenSettings()
        {
            if (_settingsFlyout != null)
                _settingsFlyout.IsOpen = true;
        }

        private void OnSettingsChanged()
        {
            _t.SetLanguage(_settingsPanel.SelectedLanguage);
            _settings.Language = _t.Language;
            _settings.ShowTooltip = _settingsPanel.ShowTooltip;
            _settings.Size = _settingsPanel.SelectedSize;

            _button.SetSize(_settings.Size);
            _button.SetTooltipEnabled(_settings.ShowTooltip);
            ApplyLanguage();
            _settingsPanel.Localize(_t);
            _settings.Save(PluginSettings.DefaultPath);
        }

        // ---------- localization ----------
        private void ApplyLanguage()
        {
            MenuItem.Header = _t["hdt_menu"];
            _alwaysShowItem.Header = _t["hdt_always_show"];
            _settingsItem.Header = _t["menu_settings"];
            if (_settingsFlyout != null)
                _settingsFlyout.Header = _t["settings_title"];
            _button.SetTip(Disconnector.IsElevated() ? _t["tooltip"] : _t["admin_warning"]);
            _button.SetContextMenu(BuildContextMenu());
        }

        private ContextMenu BuildContextMenu()
        {
            var menu = new ContextMenu();

            var skip = new MenuItem { Header = _t["menu_skip"] };
            skip.Click += (s, e) => OnSkipClicked(this, EventArgs.Empty);
            menu.Items.Add(skip);

            var settings = new MenuItem { Header = _t["menu_settings"] };
            settings.Click += (s, e) => OpenSettings();
            menu.Items.Add(settings);

            menu.Items.Add(new Separator());

            var kill = new MenuItem { Header = _t["menu_exit_game"] };
            kill.Click += (s, e) => KillGame();
            menu.Items.Add(kill);

            return menu;
        }

        // ---------- skip ----------
        private async void OnSkipClicked(object sender, EventArgs e)
        {
            if (_skipInProgress)
                return;
            _skipInProgress = true;
            _button.StartLoading();
            try
            {
                if (!await Task.Run(() => Disconnector.GameIsRunning()))
                {
                    _button.Fail(_t["err_not_running"]);
                    return;
                }

                int closed = await Task.Run(() => Disconnector.CloseAll());
                Log.Info($"HsBattleSkipper: closed {closed} connection(s)");
                if (closed == 0)
                {
                    _button.Fail(_t["err_no_connections"]);
                    return;
                }

                // Крутим спиннер, пока клиент не переподключится.
                var deadline = DateTime.UtcNow.AddSeconds(ReconnectTimeoutSeconds);
                while (DateTime.UtcNow < deadline)
                {
                    await Task.Delay(500);
                    if (await Task.Run(() => Disconnector.CountEstablished() > 0))
                        break;
                }
                _button.Finish();
            }
            catch (UnauthorizedAccessException)
            {
                _button.Fail(_t["err_need_admin"]);
            }
            catch (Exception ex)
            {
                Log.Error(ex);
                _button.Fail(ex.Message);
            }
            finally
            {
                _skipInProgress = false;
            }
        }

        private static void KillGame()
        {
            foreach (var process in Process.GetProcessesByName(Disconnector.GameProcessName))
            {
                try { process.Kill(); }
                catch { /* access denied / already gone */ }
            }
        }

        // ---------- позиция кнопки ----------
        private void RestorePosition()
        {
            if (!double.IsNaN(_settings.Left) && !double.IsNaN(_settings.Top))
            {
                _button.Left = _settings.Left;
                _button.Top = _settings.Top;
            }
            else
            {
                var area = SystemParameters.WorkArea;
                _button.Left = area.Right - 240;
                _button.Top = area.Bottom - 320;
            }
        }

        private void SavePosition()
        {
            if (_button == null)
                return;
            _settings.Left = _button.Left;
            _settings.Top = _button.Top;
        }
    }
}
