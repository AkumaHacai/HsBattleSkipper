using System;
using System.Globalization;
using System.Windows.Controls;

namespace HsBattleSkipper.HDT
{
    /// <summary>
    /// Settings UI hosted inside an HDT MahApps Flyout. Changes apply live and
    /// raise <see cref="Changed"/>; the plugin persists and applies them.
    /// </summary>
    public partial class SettingsPanel : UserControl
    {
        private bool _loading;

        /// <summary>Raised after any setting is edited by the user.</summary>
        public event EventHandler Changed;

        public string SelectedLanguage =>
            (LangCombo.SelectedItem as ComboBoxItem)?.Tag as string ?? I18n.Default;

        public double SelectedSize => SizeSlider.Value;

        public bool ShowTooltip => TooltipCheck.IsChecked == true;

        public SettingsPanel(I18n.Translator t, PluginSettings settings)
        {
            InitializeComponent();

            _loading = true;
            foreach (var code in I18n.AvailableLanguages())
            {
                var item = new ComboBoxItem { Content = I18n.LanguageNames[code], Tag = code };
                LangCombo.Items.Add(item);
                if (code == t.Language)
                    LangCombo.SelectedItem = item;
            }
            if (LangCombo.SelectedItem == null && LangCombo.Items.Count > 0)
                LangCombo.SelectedIndex = 0;

            SizeSlider.Value = settings.Size;
            SizeText(settings.Size);
            TooltipCheck.IsChecked = settings.ShowTooltip;
            _loading = false;

            Localize(t);
        }

        /// <summary>Refresh label texts for the current language.</summary>
        public void Localize(I18n.Translator t)
        {
            LangLabel.Text = t["settings_language"];
            SizeLabel.Text = t["settings_size"];
            TooltipCheck.Content = t["settings_show_tooltip"];
        }

        private void SizeText(double value) =>
            SizeValue.Text = ((int)value).ToString(CultureInfo.InvariantCulture);

        private void Raise()
        {
            if (!_loading)
                Changed?.Invoke(this, EventArgs.Empty);
        }

        private void LangCombo_SelectionChanged(object sender, SelectionChangedEventArgs e) => Raise();

        private void SizeSlider_ValueChanged(object sender, System.Windows.RoutedPropertyChangedEventArgs<double> e)
        {
            if (SizeValue != null)
                SizeText(e.NewValue);
            Raise();
        }

        private void TooltipCheck_Changed(object sender, System.Windows.RoutedEventArgs e) => Raise();
    }
}
