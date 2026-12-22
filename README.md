# RPG Lowrider
画面总是被对话框挡住？想看的内容总是被遮住？现在，用 RPG-Lowrider 把对话框往下压一点，看清每一寸该看的内容。
面向 **RPG Maker MV / MZ（Windows / NW.js 目录式发布）** 的零侵入启动器（原名 DualPaneUI）：不用改每个游戏的 `plugins.js`，不用往游戏目录塞插件文件。启动游戏时通过临时启动壳与 `inject_js_end` 运行时注入 `RPGMakerDualPaneUI`（v1.3.1）。

## 主要特性

- **默认下移底部消息窗（`compact`）**：只给画布底部增加一条空白（默认 **180px**），只移动底部 `Window_Message`，不显示第二块整屏。
- **贴底自动隐藏控制条**：平时收成窗口最底边的一条极薄半透明把手（`···`），鼠标移到窗口底边或点击时自动展开，移开自动收起。
- **底部空白滑块（0–256px，步进 4px）**：拖动实时调节消息窗下移量，刚好避开对话框遮挡。
- **保留双区四方向停靠（`dual`）**：`F10` 在 `下移消息窗 → 双区 → 原版` 之间循环。
- **小白友好 + 不强制弹出 MTool**：
  - 主界面直接提供 **选程序… / 选目录…**（自动识别改过名的启动 exe，缺少 `package.json` 时自动生成最小配置）。
  - 主界面直接提供 **选择 MTool…**（选中 MTool 根目录或 `Tool` 目录均可，设置一次永久记住）。
  - 找到 MTool 时默认**静默挂钩，不自动弹出 MTool 主界面**；之后随时打开 MTool 即可连上游戏翻译/修改。
  - 若游戏目录自带 MTool 劫持文件（`injectPath` + `version.dll` / `winmm.dll`），自动跳过 `inject.exe` 避免双重注入崩溃，让 **DualPaneUI 与 MTool 同时生效**。
  - 若 `inject.exe` 与当前游戏 NW.js 版本不兼容导致秒崩，自动快速检测并退回纯净直接启动。
- **原游戏目录零写入**：所有改动都在启动器缓存目录的临时启动壳里完成（同盘使用硬链接 + NTFS 目录联接）。

## 快速上手

1. 运行 `DualPaneUI.exe`（或从源码运行 `python dualpane_launcher.py`）。
2. 点 **选程序…** 选择游戏主程序，或点 **选目录…** 直接选择游戏文件夹。
3. *（可选）* 如果你使用 MTool，点 **选择 MTool…** 选择一次 MTool 安装目录（根目录或 `Tool` 目录都行）；不设置也能直接玩。
4. 点 **开始游戏**。

> 游戏内操作：
> - 鼠标移到**窗口底边中央**或点击 `···` 把手展开控制条，拖动 **底部空白** 滑块调节高度（默认 `180px`）。
> - `F10`：循环切换 `下移消息窗 / 双区 / 原版`
> - `F9`：当前布局开 / 关
> - `F8`：手动折叠 / 展开控制条
> - `Alt + 方向键`：切换到双区模式并停靠到左 / 上 / 右 / 下

## 命令行（自动化 / 排障）

```powershell
DualPaneUI.exe --headless --game "D:\Games\SomeGame\Game.exe" --mode auto --result-file "D:\Temp\result.json"
DualPaneUI.exe --headless --game "D:\Games\SomeGame\Game.exe" --mode mtool --open-mtool --result-file "D:\Temp\result.json"
DualPaneUI.exe --headless --game "D:\Games\SomeGame\Game.exe" --mode direct --result-file "D:\Temp\result.json"
DualPaneUI.exe --clean-cache
```

| 参数 | 说明 |
|---|---|
| `--headless` | 无界面运行，退出码 `0` 表示 `status.ok=true`，否则 `1` |
| `--mode auto\|mtool\|direct` | `auto`（默认）：有 MTool 就静默挂钩，没有或钩子崩溃时自动退回直接启动 |
| `--open-mtool` | 挂载 MTool 钩子的同时打开 MTool 主界面 |
| `--mtool-dir` | MTool 根目录、`Tool` 目录或 `MTool.exe` 路径 |
| `--side remember\|right\|left\|top\|bottom` | 双区默认停靠方向 |
| `--no-force-enable` | 不覆盖游戏内上次关闭的状态 |
| `--cache-dir` | 指定启动缓存目录 |
| `--config` | 指定配置文件路径 |
| `--timeout` | 等待注入就绪秒数（默认 `60`） |
| `--result-file` | 输出 JSON 结果文件 |
| `--clean-cache` | 安全清理已知缓存目录中未运行的启动壳（不跟随目录联接） |

## 为什么不改原游戏文件

启动器只在缓存目录创建一个临时启动壳：

| 壳内条目 | 来源 |
|---|---|
| `Game.exe`、DLL、运行时文件 | 同盘硬链接到原文件；跨盘时复制 |
| 资源目录（`www`、`data`、`img`、`audio`、`js` 等） | NTFS 目录联接指向原目录 |
| `package.json` | 保留原内容，仅设置 `inject_js_end: "dualpane-inject.js"`（缺少时自动生成最小配置） |
| `dualpane-plugin.js` / `dualpane-inject.js` | 内置插件与引导脚本 |
| `dualpane-status.json` | 运行期状态文件 |

原游戏目录的 `plugins.js`、`package.json` 和资源文件不会被修改。

## 从源码构建

要求：Windows、Python 3.10+、PyInstaller 6.x。

```powershell
# 运行单元测试
python -m unittest discover -s .\tests -p "test_*.py" -v

# 构建单文件 exe + release zip
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

`build.ps1` 支持独立仓库构建（使用内置 `payload\RPGMakerDualPaneUI.js`），产物输出在 `dist\`。

## 已知限制

- 仅支持 Windows 上目录式发布的 RPG Maker MV/MZ（NW.js）；`package.nw` / `app.nw` 打包版暂仅识别、不自动解包。
- 紧凑模式只移动底部 `Window_Message`（`_positionType === 2`），不重排文本。
- 部分游戏若对 `Game.exe` 所在路径做完整性校验，启动壳路径可能触发不同行为。
