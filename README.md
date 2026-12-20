<div align="center">

# PENTAX K-3 II Firmware Emulator

*PENTAX K-3 II 固件模拟器 · 非官方研究项目 · 宿主演示路线*

![Platform: Windows x86_64 (tested)](https://img.shields.io/badge/Platform-Windows%20x86__64%20tested-informational)
![Python: 3.13](https://img.shields.io/badge/Python-3.13-3776AB)
![Emulator: Unicorn 2.1.4](https://img.shields.io/badge/ARM-Unicorn%202.1.4-orange)
![Tests: 684 collected](https://img.shields.io/badge/tests-684%20collected-brightgreen)
![Version: 35.0.0 (unreleased)](https://img.shields.io/badge/version-35.0.0%20unreleased-lightgrey)

*Python 3.13 · Unicorn 2.1.4 ARMv7 · 宿主绘制四窗 UI · 不是固件像素 · 未发布*

</div>

---

> [!WARNING]
> **动手玩之前请先读：非官方项目、AI 参与与责任限制**
>
> 这是一个个人研究项目，和 RICOH / PENTAX 没有关系，也不是官方软件。代码、注释和文档在 AI 工具的参与下写成——虽然尽量核对，仍会有错误、遗漏与不准确的描述，请不要把它当作权威依据。
>
> 本仓库没有附带 PENTAX 的固件、引导程序或校准数据等原厂内容；需要的话请自行依法获取，并放到文档指定的路径。
>
> 模拟器里的硬件模型（SoC 外设、时序、显示、按键等）是为研究搭建的近似，未必与真机一致——**它不是硬件规格书，也不能作为真机行为的证明**。
>
> 如果你拿这个项目、或从它观察到的结果，去做真机实验、固件修改或其他操作，后果由你自己承担；作者和贡献者不对设备损坏、数据丢失、保修失效或其它任何损失负责。

---

## 这是什么

PENTAX K-3 II 固件模拟器是一个 **在 PC 上研究 K-3 II 固件与外设行为** 的实验项目。它用 Python 3.13 + Unicorn 2.1.4 搭了一个 ARMv7 执行底座，读取解码后的固件镜像、从检查点恢复并运行固件代码；同时在上面建了一套按官方手册版式画的**宿主演示界面**（`--realscreen`），用于观察和交互。

**先读这一段，避免误解：**

- 固件「自然调度 → 界面重绘」这条链路**尚未打通**（Phase A 只读探索 E1/E2/E3 全负，已止损）。
- 现在能看到的 Status / Control Panel / Live View / Playback / Menu 全是**宿主绘制**的近似版式与手册示例值，**不是固件像素，不是实时相机设置**。
- 主菜单是**宿主演示目录**（手册 Menu List 的摘录），**不是真机菜单树**；91 个顶层行中只有 14 行能打开子页。
- **不能拍照**：没有成像、镜头、存储或视频链路；Live View 是占位 HUD，Playback 画面是占位图。
- v35.0 是本地 release-candidate 证据状态：**未发布、未签名、无 tag、无 remote**。

它**不是**固件修改 / 刷机 / CFW 工具，也**不是**能替代真机的完整相机模拟器。

### 当前状态速览（2026-12-20）

| 项 | 当前状态 |
|---|---|
| 版本 | `35.0.0`（未发布、本地 RC 证据） |
| 测试 | collect **684**（源 `def test_` 670）；79 个测试文件 |
| 最近全量 gate | 684 passed, 0 skipped, 1 warning in 358.26 s（本机；代码状态同 `7f5f9a2`） |
| 界面 | `--realscreen` 四屏 + Playback 组 + 宿主菜单 P2；另有浮动屏幕 / 机身窗 / 控制窗 |
| 菜单 | 5 类 14 页签，91 顶层 + 60 组内行；**14 行**可进子页；仅 `Image Capture Settings` 的 3 个 HostParams 可改 |
| 输入 | Tk 层点击 / 直调已测；**CUA 系统级真实输入未验**（C3）；人工鼠标可点 |
| 固件自然调度 | 未解锁（Phase A 负结果，已止损） |
| 发布 | 未发布；LICENSE 未选；无 remote / tag / 签名 |

---

## 缘起

2015 年的 K-3 II 是宾得 APS-C 线上一台颇有个性的机身：约 2400 万像素、无低通滤镜的传感器，机身防抖、防尘防滴、像素偏移解析…… 但更让我们好奇的是另一个问题：一台相机的「界面」究竟有多少来自固件、多少来自硬件？在 PC 上，这件事能追到哪一步？

这个项目就出自这样的好奇：不改固件，用软件把固件周围的 ARMv7 环境与若干外设搭起来，从检查点恢复、运行固件代码，再把屏幕、按键和菜单这些「看得到的行为」一点点接出来。

目前的它，还是一个中间状态：

- 屏幕界面是宿主按官方手册版式画的近似，**不是固件自己渲染的画面**；
- 菜单是按手册 Menu List 做的目录演示，**不是真机菜单树**；
- 固件自然调度尚未打通，**不能拍照**。

如果你没有 K-3 II，希望这些按手册重画的界面能让你对它的操作逻辑有个直观印象；如果你有一台，希望这个沙盒能提供一个低风险的研究入口。能做什么、不能做什么，请看后面的「已知限制」。

---

## 运行环境

本项目只在 **一台 Windows 机器** 上开发和验证过；下面的数字都是本机实测值，不代表其他环境。

| 组件 | 要求 | 说明 |
|---|---|---|
| **操作系统** | Windows 10/11 **x86_64** | 只在 Windows x64 上测过；Linux / macOS / ARM 未验证。UI 使用 Tk，部分工具用 Win32 API（DPI / 窗口 / soak）。 |
| **Python** | **3.13.x**（本机 3.13.12） | 需要标准库 `tkinter`。请用独立的 Python 3.13 环境。 |
| **依赖** | `unicorn==2.1.4`、`Pillow==12.1.1` | 运行所需。测试另需 `pytest==9.0.2`、`capstone==5.0.9`（本机版本，非硬性锁定）。 |
| **显示** | 2560×1440 / 100% 缩放单屏（已测） | 主窗 1034×1293（外框 1036×1325）。`--sim-workarea` / `--ui-scale` 是显式模拟，不是真实 DPI 验证。 |
| **内存** | 建议 4 GB+ | 四窗 `--auto` 一小时 soak 实测 Working Set 约 193–198 MiB。 |
| **GPU / 网络** | 不需要 | 纯 CPU + 本地文件；运行时不需要联网。 |
| **磁盘** | 源码约 26 MB | 另需 `p0_image.bin` 16.8 MB；便携包约 130 MB / zip 41 MB（ignored，本地构建产物，未发布）。 |

---

## 固件与必需资产（不随仓库分发）

本仓库**不包含**任何 PENTAX 固件或派生镜像。要完整运行 `--realscreen`，请在仓库根放好以下文件（都被 `.gitignore` 忽略）：

| 文件 | 大小 | SHA-256 | 必需？ |
|---|---:|---|---|
| `_analysis/p0_image.bin` | 16,838,656 B | `1b87bf35b290e4b4e8910beb4055c34f97504b65e249ad65e5ccc0402bd14cfc` | **是** |
| `_checkpoints/boot.k3s` | 859,973 B | `9bbf202b4ada8b9de6e26d971cb0f7a753e86a836b875808598cdd81b16add42` | 可选（无则走 `cold` 启动） |

- `p0_image.bin`：K-3 II 官方固件 v1.12（`fwdc230b.bin`，Gen-1 容器）的**解码镜像**，用 `python -m k3ii.cli.probe decode <固件路径> --out _analysis/p0_image.bin` 生成。请从官方渠道或自己的备份获取固件，并确认来源与合法性。
- `boot.k3s`：跑到约 1.14e9 条指令时的检查点（约 30–60 分钟，生成脚本在主工作区的 `_analysis/make_checkpoint.py`）。没有它也走 `cold` 路径；缺失时部分固件相关功能不可用。
- **不要把固件、检查点或含个人信息的 dump 发到 Issue / 公开仓库里。**
- 无资产时仍可运行 `--ui-info` 这类只读诊断；`--realscreen` 需要 `p0_image.bin`。

---

## 开始使用

### 一键启动（Windows）

1. 安装 Python 3.13 x64 并安装依赖：`python -m pip install unicorn==2.1.4 Pillow==12.1.1`
2. 按上一节把 `p0_image.bin`（必需）与 `boot.k3s`（可选）放到指定位置。
3. 双击仓库根目录的 **`启动-PENTAX-K3II模拟器.bat`**。脚本会自动寻找 Python 3.13，并以四窗命令启动；额外参数会原样传给 `run_ui.py`（如 `--ui-theme forest`）。

它等价于：

```powershell
python run_ui.py --realscreen --auto --float-monitor --body-window --controls-window
```

### 常用参数（节选）

| 参数 | 作用 |
|---|---|
| `--realscreen` | 手册示意屏路线：四屏 + Playback 组 + 宿主演示菜单（本 README 的主界面） |
| `--float-monitor` / `--body-window` / `--controls-window` | 再开浮动屏幕 / 机身窗 / 控制窗 |
| `--ui-theme origin\|daylight\|nordic\|midnight\|forest` | 5 套宿主界面配色（F9 循环） |
| `--ui-scale auto\|0.75..2.0`、`--sim-workarea WxH` | 响应式缩放 / 模拟小屏（显式模拟，不改变真实显示器） |
| `--ui-info` | 只读诊断：屏幕/工作区/DPI/适配分类的 JSON（不建窗） |
| `--prefs-file PATH` | 保存/恢复宿主窗口偏好（UI 主题、面板开关、位置等） |
| `--selfcheck` | 不开窗，跑一遍四种屏幕源自检 |
| `--help` | 全量选项 |

### 菜单怎么走（重点是 4WOK）

- 点 **MENU** 进菜单（A1 起）。根页 **4WU/4WD** 选行，**4WL/4WR** 切 14 个页签，**MENU** 退出。
- **带 ▶ 的行才能用 4WOK 进入**（91 个顶层行里只有 **14 行**有 ▶）：
  - `Image Capture Settings`（A1 第 3 行）→ `4WOK` → 4 项可调子菜单 → `4WD` 选 `JPEG Recorded Pixels` → `4WR` 改值（24M → 14M）→ `4WOK` 确认。
  - `HDR Capture`、`Lens Correction`、`Slideshow` 等 → 只读 detail 子页。
- **默认高亮第 1 行 `Exposure Mode` 没有 ▶**，直接按 4WOK 只会显示提示；请先 `4WD` 到带 ▶ 的行。
- **屏幕上的菜单行/图元不可点**；请点窗口下方的 13 键条（7+6）：6 直读 + `LIVE` + `PLAY` + `4WU/4WD/4WL/4WR/4WOK`。
- 可复现的三步：`MENU → 4WD×2 → 4WOK → 4WD → 4WR → 4WOK → MENU`。

### 宿主快捷键（12 项）

`F5` 抓一帧 · `F6` 浮动屏幕窗 · `F7` 机身窗 · `F8` 控制窗 · `[` / `]` 前拨轮 · `,` / `.` 后拨轮 · `Ctrl+R` 恢复手册示例 · `F9` 界面配色 · `F10` 整理窗口 · `F11` 机身面。

### 其他入口

- `python run_ui.py --ui-info` — 不建窗的视口/DPI 诊断。
- `python run_demo.py --fast` — 基线启动自检（旧路线；详见 `run_demo.py --help`）。
- `python -m pytest -q` — 全量测试（需要资产）。

---

## 目前已实现的范围（v35.0）

### ARMv7 模拟底座（`k3ii/engine`、`devices`、`host`、`bus`、`firmware`）

- Python 3.13 + Unicorn 2.1.4；Cortex-A9 模型、CPSR 语义修正、异常进入、中断/定时器、第二核启动协议、状态快照（checkpoint）。
- 设备模型（DPU / LVDS / USIO / 时钟 / DDR 等）、固件容器解码与校验（`k3ii.cli.probe decode|verify`）、按键矩阵的固件采样（`CMatrixSwitchService`，0x0209BFE8）。
- 这条路线坚持**不改固件镜像、不写回检查点**（零补丁）。
- 能跑多少固件代码、能不能自然出界面，以「已知限制」为准。

### `--realscreen`：按官方手册版式画的宿主示意屏

版面来自官方手册印刷 p.10/12/13/11/14–15（PDF p.12/14/15/13/16–17），**全部由宿主 PIL 绘制**：

| 画面 | 内容 |
|---|---|
| Status Screen | 26 个字段的手册示例值 |
| Control Panel | A / Live View / C 三变体（24/28、20/28 字段） |
| Shooting Info Display selection | 取景器 4 选项（只显示） |
| Live View 页 | 占位 HUD（26 字段），不是真实取景 |
| Playback 组 | Standard、5 项 selection 浮层、Histogram（Brightness/RGB）、Detailed Still 46 项两页 / Movies 28 项、No Information Display |
| 宿主演示菜单 | 见下节 |

### 宿主演示菜单 P2

- **5 类 14 页签**：Rec. Mode A1–A4、Playback B1、Movie C1、Set-up D1–D4、Custom Setting E1–E4；**91 个顶层行 + 60 个组内行**。
- `4WL/4WR` 跨页签（14 页签循环）、`4WU/4WD` 选行、`4WOK` 进可调子菜单或只读 detail、`MENU` 返回/退出；Playback 内 MENU→B1，退出回原回放页。
- **只有 14 个顶层行有 ▶**（13 个只读 detail + 1 个可调子菜单）；其余 77 行 4WOK 只给提示。
- 可编辑的只有 `Image Capture Settings` 的 3 个 HostParams：`File Format` / `JPEG Recorded Pixels` / `JPEG Quality`；RAW File Format 仅 PEF 示例；detail 是手册默认/示例值，只读。
- 根页与 detail 值可以有差异（例如 A1 HDR 根显示 `HDR AUTO`，detail 显示 `Off`），并在文档里注明。

![v35.0 宿主演示菜单联系人表（宿主绘制，非固件像素）](docs/images/k3ii-v35-menu-contact-sheet.png)

### 宿主参数、窗口与快捷键

- **16 个 HostParams**（5 组：曝光 / 测光·对焦 / 色彩·效果 / 画质 / 驱动·闪光），用虚拟前/后拨轮和参数台步进；changed-only，默认不改像素。
- **5 套宿主界面主题**：origin / daylight / nordic / midnight / forest；12 项宿主快捷键（F5–F11、`[` `]` `,` `.`、Ctrl+R）。
- **4 窗**：主窗 1034×1293、浮动屏幕（宿主镜像）、机身窗（三面矢量）、控制窗；`--prefs-file` 保存窗口偏好；`--body-face` 可切机身面。
- **响应式**：`--ui-scale`、compact 滚动宿主、`panel_layout` 自动排布、`--sim-workarea` 显式模拟小屏；`--ui-info` 只读诊断。

### 工程化

- **684 tests**（collect；源 `def test_` 670）；`tools/` 7 个：`doc_guard`、`collect_receipts`、`ci_local`、`release_check`、`build_portable`、`ui_soak`、`real_input_probe`。
- 本地分层 CI：`python tools/ci_local.py --layer docs|fast|full`；`python run_ui.py --selfcheck`。
- 长稳（本机）：四窗 `--auto` 到 3600s（origin 与 forest 各 1 小时）、compact125 1800s，全 PASS——**`--auto` 并不驱动真实菜单交互**。
- 便携评估：CPython 3.13.12 + Tcl/Tk + unicorn 2.1.4 + Pillow 12.1.1 的 zip（43,053,315 B / 1,887 entries / SHA-256 `491efc72…382ac1b`）；本机解包 + 隔离 PYTHONPATH 验证通过，未发布。

---

## 测试与验证

```powershell
python -m pytest -q                      # 全量测试（需资产）
python tools/ci_local.py --layer docs    # 文档守卫 + 一致性 + doc audit
python tools/ci_local.py --layer fast    # docs + 22 UI focused + C4 + session
python tools/ci_local.py --layer full    # docs + 全量 pytest + verify_* + selfcheck + demo
python run_ui.py --selfcheck             # 不开窗自检
```

- 最近一次同代码状态的全量 gate（2026-12-20）：**684 passed, 0 skipped, 1 warning in 358.26 s**（run `7f5f9a2`）。日志里还有已知的 unicorn 寄存器 warning 与 Windows first-chance AV 噪声（已归因，`exit 0`，不影响测试结果）。
- clean-clone（解包到新目录）全过；独立 reviewer 终评 0 Blocker / 0 剩余 Major。详见 [收口 v35.0](docs/PENTAX-K3II-收口-v35.0-2026-12-20.md)。
- 口径：本机 Windows x64、2560×1440 / 100%、单屏。**不跨环境外推。**

---

## 文档导航

| 文档 | 内容 |
|---|---|
| [当前入口 v35.0](docs/PENTAX-K3II-当前入口-v35.0-2026-12-20.md) | 功能、怎么试、验证摘要、诚实边界（**先读这个**） |
| [收口 v35.0](docs/PENTAX-K3II-收口-v35.0-2026-12-20.md) | 阶段收口与收据 |
| [最终验收 v35.0](docs/PENTAX-K3II-最终验收-v35.0-2026-12-20.md) | 验收对表 |
| [自主推进 v35.0](docs/PENTAX-K3II-自主推进-v35.0-2026-12-20.md) | 过程记录 |
| [发布前清单 v35.0](docs/PENTAX-K3II-发布前清单-v35.0-2026-12-20.md) | 未发布原因与未勾选项 |
| [长期自主完善计划 v36.0](docs/PENTAX-K3II-长期自主完善计划-v36.0-2026-12-20.md) | 下一步计划（设计稿，未执行） |
| [文档索引 v35.0](docs/PENTAX-K3II-文档索引-v35.0-2026-12-20.md) | 文档地图 / 历史快照 |

> 内部研究记录（`_analysis/`，数千份报告/数据）不在本发布集中；本发布集只带这些当前文档与 13 张 v35 截图。

## 目录结构

```text
k3ii/         模拟器 + 宿主 UI 源码（engine / devices / host / bus / firmware / ui / cli）
tests/        pytest 回归（684 collected）
tools/        本地 CI / 长稳 / 便携 / 文档守卫 / 发布检查
docs/         当前 v35.0 / v36.0 文档 + 截图
run_ui.py     UI 入口（--realscreen → 四窗）
run_demo.py   旧基线 demo / 探针入口
启动-PENTAX-K3II模拟器.bat   一键启动（Windows）
```

---

## 已知限制与诚实边界

- **不是固件像素**：所有 `--realscreen` 画面都是宿主 PIL 按手册版式画的近似，不是固件自己渲染的帧——固件自然调度链路尚未解锁。
- **不是完整菜单树**：菜单 P2 是手册 Menu List 的摘录目录；只有 14/91 个顶层行有子页（13 个只读 detail + 1 个可编辑子菜单）；只读 detail 不改值；根页与 detail 的值可能不一致。
- **不能拍照**：没有成像 / 镜头 / 存储 / 视频链路；Live View、Playback 都是占位。
- **真实系统输入未在自动化里验证**：C3 的 CUA 系统输入未成功（window-directed click 不达 Tk；`useSystemInput:true` 走审批超时）。交互测试主要靠 Tk `event_generate` / 直接调用；**人工用鼠标点虚拟键条是可以的**。
- **未验证真实 DPI / 多显示器**：只在 2560×1440 / 100% 单屏上测；`--sim-workarea 1366x728 --ui-scale 1.25` 是显式模拟；compact125 的 1800s soak 只证明模拟工作区。
- **长稳仅 `--auto`**：soak 不驱动真实菜单交互；跨轮绝对内存基线不同（约 193–198 MiB），不外推更长时间或其他主题。
- **便携包 / 构建**：仅本机验证；未在无 Python 干净机、非 Windows、ARM 上验证；未验双击 bat 的交互关闭；zip 非字节可复现；第三方许可文本仍有缺口。
- **工程流程**：无远端 CI、签名、发布流水线；reviewer 是独立子代理，不是外部审计。
- **未发布**：无 remote、无 tag、未签名；**LICENSE 尚未选定**；公开再分发前请先补齐 README / LICENSE / 第三方许可。

---

## 许可证与再分发

**当前仓库没有 LICENSE 文件，许可证尚未选定**——本仓库是本地 release-candidate / staging 状态，不是已发布的开源项目。在补齐许可证与第三方许可声明之前，请勿把它当作可自由再分发的代码。

- 发布前待补：项目 LICENSE、第三方许可（Unicorn、Pillow、CPython / Tcl-Tk 等）、SBOM、可复现构建 / 签名。
- 这个项目更适合作为学习、研究与交流的素材。我们不鼓励把它或改头换面的版本用于付费教程、转卖打包等营利性发布。

---

## 致谢

1. **[FUJIFILM GFX100S Emulator](https://github.com/moeKiwiSAMA/gfx100s-emulator)**（作者 moeKiwiSAMA）—— 在项目起步和工程组织上给了我们很多启发：比如怎样如实记录未知、用快照和 profiles 让实验更便宜、把证据和结论分开写。主工作区里留着一份当时的逐条对照笔记 `docs/PENTAX-K3II-GFX借鉴分析-2026-11-29.md`（不在本发布集）。GFX100S Emulator 是另一个独立项目，与本项目没有隶属关系，也没有为它背书；衷心感谢它公开分享的经验。
2. **RICOH / PENTAX** —— 创造了 K-3 II 与官方使用手册；本项目的屏幕字段、菜单目录与版式参考了手册。PENTAX、K-3 II 等商标归其所有者所有。
3. **[Unicorn Engine](https://github.com/unicorn-engine/unicorn)**（2.1.4）、**Python**、**[Pillow](https://python-pillow.org/)**、**Tcl/Tk**、**[Capstone](https://www.capstone-engine.org/)**、**pytest** 以及所有开源工具的维护者。
4. 所有在本项目文档与证据中提供过独立评审 / 复核的子代理与工具。

---

*PENTAX、K-3 II 是 RICOH IMAGING COMPANY, LTD. 的商标。本项目独立，与 RICOH / PENTAX 没有关联或获其背书。*

*最后更新：2026-12-20*

