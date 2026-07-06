# HsBattleSkipper

Skip the combat animation in Hearthstone Battlegrounds with a quick disconnect.
The battle outcome is computed server-side, so nothing about the result changes —
the client reconnects and fast-forwards straight back to Bob's Tavern.

Two versions, both built around the same overlay button design and the same
disconnect mechanism:

- **Python app** (`python assets/`) — a standalone overlay button.
- **Hearthstone Deck Tracker plugin** (`C# HTD plugin/`) — the same button,
  built into [HDT](https://github.com/hearthsim/hearthstone-deck-tracker).

Other languages: [Русский](README.ru.md) · [中文](README.zh.md)

## How it works

Two skip methods, selectable in Settings:

1. **Close TCP (recommended, default)** — finds the game's established TCP
   connections and deletes them via the WinAPI `SetTcpEntry` (the same
   technique TCPView uses). Instant, leaves nothing behind in the system,
   does not touch the firewall, works with VPNs.
2. **Firewall block (fallback, Python version only)** — temporarily adds an
   outbound-block rule for `Hearthstone.exe` in Windows Firewall, then
   removes it. The rule is guaranteed to be cleaned up (including after a
   crash of this tool).

Both methods require **administrator rights** (the app/HDT asks for
elevation automatically or must be launched as admin).

## Settings (both versions)

- **Language** — English, Russian, or Chinese. On first run the language
  follows the system locale/UI culture, falling back to English.
- **Button size** — 90–260 px.
- **Show hint on hover** — toggle the parchment tooltip.

## Python app

### Install (simple)

1. Download `HsBattleSkipper.exe` from the [Releases](../../releases) page.
2. Run it. Accept the UAC prompt (administrator rights are required to close
   the game's connection).
3. During a Battlegrounds match, click the overlay button to skip the battle.

That's it — no installation, no dependencies.

### UI

A Hearthstone-style circular overlay button (PySide6, drawn entirely in
code) floats on top of the game:

- **Left click** — skip the battle: spinner runs until the client
  reconnects, then a checkmark is shown. Errors appear on a parchment
  tooltip next to the button.
- **Drag** — move the button anywhere; the position is remembered.
- **Right click** — menu: skip, open **Settings…**, kill the game, quit.

All settings (language, size, tooltip, method) persist in
`~/.hsbattleskipper.json`.

`python assets/main_tk.py` is a legacy tkinter UI kept as a
dependency-free fallback.

### Run from source

```
pip install -r requirements.txt
python "python assets/main.py"
```

Requires Python 3.10+ on Windows.

### Build the exe yourself

```
pip install pyinstaller
pyinstaller build.spec
```

The result is `dist/HsBattleSkipper.exe` with an embedded UAC manifest.

## Hearthstone Deck Tracker plugin

### Install (a bit more involved)

1. Fully close Hearthstone Deck Tracker if it's running.
2. Download `HsBattleSkipper.HDT.dll` from the [Releases](../../releases) page.
3. Copy it into `%AppData%\HearthstoneDeckTracker\Plugins`
   (open with <kbd>Win</kbd>+<kbd>R</kbd> → paste that path → Enter; create
   the `Plugins` folder if it isn't there yet).
4. Start HDT **as administrator** (right click the shortcut → "Run as
   administrator") — this is required, otherwise the plugin cannot close
   the game's connection.
5. Go to Options → Tracker → Plugins, and enable **HS Battle Skipper**.
6. The overlay button appears automatically once you're in a Battlegrounds
   match. Click it to skip the battle.

### Settings

Open Settings either from the plugin's button in Options → Tracker →
Plugins, or by right-clicking the overlay button → Settings. It's a native
HDT panel that slides in from the side, matching your HDT theme. Settings
persist in `%AppData%\HearthstoneDeckTracker\HsBattleSkipper.json`.

### Build from source

Requires the installed HDT for the assembly reference:

```
msbuild "C# HTD plugin/HsBattleSkipper.HDT/HsBattleSkipper.HDT.csproj" -restore -p:Configuration=Release
```

Override the HDT path if needed: `-p:HdtDir=C:\...\HearthstoneDeckTracker\app-X.Y.Z`.
The build copies `HsBattleSkipper.HDT.dll` into
`%AppData%\HearthstoneDeckTracker\Plugins` automatically.

> Note: HDT refuses to load any plugin whose metadata declares a P/Invoke to
> `iphlpapi.dll` (it blacklists the older reconnector plugins this way). The
> plugin therefore resolves `GetExtendedTcpTable`/`SetTcpEntry` dynamically via
> `LoadLibrary`/`GetProcAddress` (see `Native/Iphlpapi.cs`), so only `kernel32`
> imports appear in the assembly and the plugin loads normally.

## Disclaimer

The disconnect trick does not alter game results and is widely known, but
Blizzard may consider intentional disconnecting a violation of the EULA.
Use at your own risk.

---

Authors: @Akumanion & @fenomenom1
