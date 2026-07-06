# HsBattleSkipper

通过快速断开连接来跳过炉石传说酒馆战棋的战斗动画。战斗结果由服务器计算，
所以断线不会改变任何结果——客户端会重新连接，并直接返回酒馆。

两个版本，基于同一套悬浮按钮设计和同一种断线机制：

- **Python 应用**（`python assets/`）——独立的悬浮按钮程序。
- **Hearthstone Deck Tracker 插件**（`C# HTD plugin/`）——同样的按钮，
  集成到 [HDT](https://github.com/hearthsim/hearthstone-deck-tracker) 中。

其他语言：[English](README.md) · [Русский](README.ru.md)

## 工作原理

设置中可切换两种跳过方式：

1. **关闭 TCP 连接（推荐，默认）**——查找游戏已建立的 TCP 连接，通过
   WinAPI `SetTcpEntry`（与 TCPView 相同的技术）将其关闭。即时生效，不
   会在系统中留下任何痕迹，不涉及防火墙，也适用于 VPN 环境。
2. **防火墙阻断（备用方式，仅 Python 版本）**——临时为 `Hearthstone.exe`
   添加一条出站阻断规则，随后自动删除。即使工具崩溃，规则也保证会被
   清除。

两种方式都需要**管理员权限**（应用/HDT 会自动请求提升权限，或需要以
管理员身份启动）。

## 设置（两个版本通用）

- **语言**——英语、俄语或中文。首次运行时会根据系统语言/界面文化自动
  选择，默认回退为英语。
- **按钮大小**——90–260 像素。
- **悬停时显示提示**——开关羊皮纸样式的提示气泡。

## Python 应用

### 安装（简单）

1. 在 [Releases](../../releases) 页面下载 `HsBattleSkipper.exe`。
2. 运行它，接受 UAC 提权请求（关闭游戏连接需要管理员权限）。
3. 在酒馆战棋对局中，点击悬浮按钮即可跳过战斗。

就这么简单——无需安装，无需任何依赖。

### 界面

一个炉石传说风格的圆形悬浮按钮（PySide6，全部代码绘制）悬浮在游戏
上方：

- **左键点击**——跳过战斗：转圈动画会持续到客户端重新连接，然后显示
  对勾。出错时会在按钮旁的羊皮纸提示上显示。
- **拖动**——可以把按钮拖到任意位置，位置会被记住。
- **右键点击**——菜单：跳过战斗、打开**设置…**、关闭游戏、退出。

所有设置（语言、大小、提示、方式）都保存在 `~/.hsbattleskipper.json`
中。

`python assets/main_tk.py` 是保留的旧版 tkinter 界面，作为无额外依赖
的备用方案。

### 从源码运行

```
pip install -r requirements.txt
python "python assets/main.py"
```

需要 Windows 上的 Python 3.10 或更高版本。

### 自行构建 exe

```
pip install pyinstaller
pyinstaller build.spec
```

生成的 `dist/HsBattleSkipper.exe` 已内置 UAC 提权清单。

## Hearthstone Deck Tracker 插件

### 安装（稍微复杂一点）

1. 如果 Hearthstone Deck Tracker 正在运行，请完全关闭它。
2. 在 [Releases](../../releases) 页面下载 `HsBattleSkipper.HDT.dll`。
3. 将其复制到 `%AppData%\HearthstoneDeckTracker\Plugins`
   （按 <kbd>Win</kbd>+<kbd>R</kbd>，粘贴该路径后回车；如果没有
   `Plugins` 文件夹，请自行创建）。
4. 以**管理员身份**启动 HDT（右键点击快捷方式 → "以管理员身份运行"）——
   这是必须的，否则插件无法关闭游戏连接。
5. 进入 设置 → Tracker → 扩展，启用 **HS Battle Skipper**。
6. 一旦进入酒馆战棋对局，悬浮按钮会自动出现。点击它即可跳过战斗。

### 设置

可以通过 设置 → Tracker → 扩展 中插件的按钮打开设置，也可以右键点击
悬浮按钮 → 设置。这是 HDT 原生的侧边滑出面板，会自动匹配你的 HDT 主
题。设置保存在
`%AppData%\HearthstoneDeckTracker\HsBattleSkipper.json` 中。

### 从源码构建

需要已安装的 HDT 以提供程序集引用：

```
msbuild "C# HTD plugin/HsBattleSkipper.HDT/HsBattleSkipper.HDT.csproj" -restore -p:Configuration=Release
```

如有需要可指定 HDT 路径：
`-p:HdtDir=C:\...\HearthstoneDeckTracker\app-X.Y.Z`。构建会自动将
`HsBattleSkipper.HDT.dll` 复制到
`%AppData%\HearthstoneDeckTracker\Plugins`。

> 注意：HDT 会拒绝加载任何在元数据中声明了对 `iphlpapi.dll` 的
> P/Invoke 调用的插件（老版本的 reconnector 插件就是这样被拉黑的）。
> 因此本插件通过 `LoadLibrary`/`GetProcAddress`
> 动态解析 `GetExtendedTcpTable`/`SetTcpEntry`（见
> `Native/Iphlpapi.cs`），使程序集中只保留 `kernel32` 的导入，从而能
> 正常加载。

## 免责声明

断线技巧不会改变游戏结果，且已被广泛知晓，但暴雪可能将故意断线视为
违反用户协议。使用风险自负。

---

作者：@Akumanion & @fenomenom1
