using System;
using System.Diagnostics;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Effects;
using System.Windows.Threading;

namespace OverlayButton
{
    /// <summary>
    /// Hearthstone-style overlay "Skip Battle" button.
    /// .NET Framework 4.7.2 / C# 7.3. Всё нарисовано XAML-ом, без файлов-ассетов.
    /// </summary>
    public partial class MainWindow : Window
    {
        // ==================== НАСТРОЙКИ ====================
        private const double ButtonSize = 160;              // диаметр кнопки, px
        private static readonly Color Glow =
            Color.FromRgb(0x45, 0xD5, 0xFF);                // цвет магического свечения
        private const double LoadingSeconds = 2.5;          // демо: длительность спиннера
        // ===================================================

        private const double BaseCanvas = 200;              // базовый холст (160 + поле)
        private const string Runes = "\u16A0\u16A2\u16A6\u16A8\u16B1\u16B2\u16B7\u16B9\u16BA\u16BE\u16C1\u16C3\u16C7\u16C8";

        private static readonly Brush RuneIdleBrush =
            new SolidColorBrush(Color.FromRgb(0x4E, 0x3A, 0x16));
        private readonly Brush _runeHoverBrush = new SolidColorBrush(Glow);

        private bool _hovered;
        private bool _pressed;
        private string _mode = "idle";                      // idle | loading | done
        private bool _moved;
        private Point _dragScreenOrigin;
        private Point _winOrigin;

        /// <summary>Срабатывает при клике (без перетаскивания).</summary>
        public event EventHandler SkipClicked;

        public MainWindow()
        {
            InitializeComponent();

            double scale = ButtonSize / 160.0;
            Scaler.Width = BaseCanvas * scale;
            Scaler.Height = BaseCanvas * scale;
            TipRoot.Width = 280 * scale;
            TipText.FontSize = 14 * scale;
            TipText.Margin = new Thickness(20 * scale, 18 * scale, 20 * scale, 18 * scale);

            BuildRunes();

            SkipClicked += (s, e) => Debug.WriteLine("SKIP BATTLE clicked");
        }

        private void BuildRunes()
        {
            const double runeRadius = 69;   // радиус кольца рун (в базовых координатах)
            int n = Runes.Length;
            for (int i = 0; i < n; i++)
            {
                var tb = new TextBlock
                {
                    Text = Runes[i].ToString(),
                    Width = 24,
                    Height = 24,
                    TextAlignment = TextAlignment.Center,
                    FontFamily = new FontFamily("Segoe UI Historic, Georgia"),
                    FontSize = 12,
                    FontWeight = FontWeights.Bold,
                    Foreground = RuneIdleBrush
                };
                var tg = new TransformGroup();
                tg.Children.Add(new TranslateTransform(0, -runeRadius));
                tg.Children.Add(new RotateTransform(360.0 / n * i, 12, 12));
                tb.RenderTransform = tg;
                Canvas.SetLeft(tb, 80 - 12);
                Canvas.SetTop(tb, 80 - 12);
                RuneCanvas.Children.Add(tb);
            }
        }

        // ---------- геометрия ----------
        private static bool InsideCircle(Point p)
        {
            double dx = p.X - BaseCanvas / 2, dy = p.Y - BaseCanvas / 2;
            return Math.Sqrt(dx * dx + dy * dy) <= 80;
        }

        // ---------- состояния ----------
        private void SetHovered(bool value)
        {
            if (_hovered == value) return;
            _hovered = value;

            Aura.Opacity = value ? 1 : 0;
            ChevronGlow.BlurRadius = value ? 22 : 10;
            ChevronGlow.Opacity = value ? 1.0 : 0.75;
            foreach (TextBlock tb in RuneCanvas.Children)
            {
                tb.Foreground = value ? _runeHoverBrush : RuneIdleBrush;
                tb.Effect = value
                    ? new DropShadowEffect { Color = Glow, BlurRadius = 8, ShadowDepth = 0, Opacity = 1 }
                    : null;
            }
            Ring.Effect = value
                ? new DropShadowEffect { Color = Glow, BlurRadius = 30, ShadowDepth = 0, Opacity = 0.9 }
                : new DropShadowEffect { Color = Colors.Black, BlurRadius = 26, ShadowDepth = 8, Direction = 270, Opacity = 0.6 };

            Tip.IsOpen = value;
        }

        private void SetPressed(bool value)
        {
            if (_pressed == value) return;
            _pressed = value;
            PressShift.Y = value ? 3 : 0;
            PressScale.ScaleX = PressScale.ScaleY = value ? 0.97 : 1.0;
            PressShade.Opacity = value ? 0.25 : 0;
        }

        // ---------- мышь ----------
        private void Root_MouseMove(object sender, MouseEventArgs e)
        {
            SetHovered(InsideCircle(e.GetPosition(Root)));

            if (_pressed && e.LeftButton == MouseButtonState.Pressed)
            {
                Point screen = PointToScreen(e.GetPosition(this));
                double dx = screen.X - _dragScreenOrigin.X;
                double dy = screen.Y - _dragScreenOrigin.Y;
                if (Math.Abs(dx) + Math.Abs(dy) > 4) _moved = true;
                Left = _winOrigin.X + dx;
                Top = _winOrigin.Y + dy;
            }
        }

        private void Root_MouseLeave(object sender, MouseEventArgs e)
        {
            SetHovered(false);
            SetPressed(false);
        }

        private void Root_MouseDown(object sender, MouseButtonEventArgs e)
        {
            if (!InsideCircle(e.GetPosition(Root))) return;
            SetPressed(true);
            _moved = false;
            _dragScreenOrigin = PointToScreen(e.GetPosition(this));
            _winOrigin = new Point(Left, Top);
            Root.CaptureMouse();
        }

        // ---- анимация клика: >> -> спиннер -> галочка -> >> ----
        public void StartLoading(double autoFinishSeconds = -1)
        {
            if (_mode != "idle") return;
            _mode = "loading";
            Fade(Chevrons, 0);
            Fade(Spinner, 1);
            var spin = new DoubleAnimation(0, 360, TimeSpan.FromSeconds(0.9))
            {
                RepeatBehavior = RepeatBehavior.Forever
            };
            SpinRotate.BeginAnimation(RotateTransform.AngleProperty, spin);
            if (autoFinishSeconds > 0) Delay(autoFinishSeconds, Finish);
        }

        public void Finish()
        {
            if (_mode != "loading") return;
            _mode = "done";
            Fade(Spinner, 0);
            Fade(CheckMark, 1);
            Delay(1.1, () =>
            {
                _mode = "idle";
                SpinRotate.BeginAnimation(RotateTransform.AngleProperty, null);
                Fade(CheckMark, 0);
                Fade(Chevrons, 1);
            });
        }

        private static void Fade(UIElement el, double to)
        {
            el.BeginAnimation(UIElement.OpacityProperty,
                new DoubleAnimation(to, TimeSpan.FromSeconds(0.25)));
        }

        private static void Delay(double seconds, Action action)
        {
            var t = new DispatcherTimer { Interval = TimeSpan.FromSeconds(seconds) };
            t.Tick += (s, e) => { t.Stop(); action(); };
            t.Start();
        }

        private void Root_MouseUp(object sender, MouseButtonEventArgs e)
        {
            Root.ReleaseMouseCapture();
            if (_pressed)
            {
                SetPressed(false);
                if (!_moved)
                {
                    SkipClicked?.Invoke(this, EventArgs.Empty);
                    // демо: спиннер -> галочка -> обратно >>.
                    // В плагине вызывайте StartLoading() и затем Finish() по факту восстановления соединения.
                    StartLoading(LoadingSeconds);
                }
            }
        }
    }
}
