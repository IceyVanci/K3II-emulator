# m109 · v35.0 Phase C 只读侦察与设计（响应式 / 真实输入 / 便携 / 长稳）

> 状态：只读侦察完成（未改代码/测试/文档/配置，未跑 gate，未安装软件，未提交）。基线 `a6b2e9e`（v35.0 Phase B P2）；本轮只写本文件。
> 方法：静态阅读 + 只读探针（`$env:TEMP` 临时脚本，无库内写入）：Win32/Tk 指标、hidden-Tk 需求尺寸、`arrange_positions` 几何模拟。未做 3 分钟以上的真实长稳。

## 0. 结论摘要（先看这 10 条）

1. **无任何 DPI 感知**：`k3ii/` 无 `SetProcessDpiAwareness*`/`tk scaling` 调用；本机 Python 3.13.12 + Tk 8.6.15 在 Tk 创建前后 `GetProcessDpiAwareness=0`（UNAWARE）。125%/150% 下 Windows 做位图虚拟化：`winfo_screenwidth/height` 变小、字体/窗口整体被拉伸模糊，代码不参与。
2. **主窗硬锁 1034×1293，无 min/max size、无滚动**：`run_ui.py:215` → `app.py:50-55,146-147`。全仓 `k3ii/` 无 `minsize|maxsize|Scrollbar|yview`。用户可手动缩小，但缩到 696 高时 help 被压到 154px，dials+params 整块 `mapped=0`（实测）。
3. **v35 P2 后已轻微超预算**：100% 下 `main_size` 仍 1293，但实测 menu root 页 `root.winfo_reqheight()=1310`（1310 是 `_analysis/refs/v34_measure_heights_1034.py` 复跑得 max reqheight；v34 时为 1293）。1034×1293 实际映射时 help=379、params 被压成 183（req 200）。另 menu root `caption_label reqwidth=1220 > 1034`（root reqw 1240），**无 wraplength，长 caption 会被横切**。
4. **工作区不是全屏**：`app.py:1307` 用 `winfo_screenwidth/height`；本机 `SPI_GETWORKAREA` 实测 = 2560×1392（任务栏 48px），Tk screen=2560×1440。`arrange_panels` 用 1440 算，底部可到 1436（现有测试 `test_ui_panels.py:246` 甚至断言 `==1436 <= 1440`），**会钻到任务栏下约 44px**。
5. **小屏排布直接失败（模拟）**：1366×768 三面板（size_hint 用 v24–v33 实测量 515×440 / 790×312 / 587×658）→ `arrange_positions((0,0,1034,1293),…)` 返回 `float(4,4) body(527,4) controls(4,452)`：三窗全压主窗，controls 底 1110>768。1280×720 → `float(4,4) body(4,452) controls(4,772)`，controls 底 1430>720。逻辑屏 1092×614/911×512/1024×576/853×480 同样全部命中 fallback，controls 底 1430。`arrange_positions` 兜底（`window_layout.py:191-202`）不检查屏界、不检查 anchor 重叠；测试 `test_ui_window_layout.py:145-152` 也只断言 panels 互不叠且非负。
6. **125%/150% 数量级（模拟 tk scaling，DPI 感知路径）**：100% req=792×1276；125% req=808×1409（help 345→421、dials 173→197、params 200→225）；150% req=967×1739（help=671、dials=230、params=263、bar 42）。若照此启用 DPI 并保持 geometry 锁 1293，125% 会被裁约 116px、150% 约 446px；若维持 unaware，125% 1366×768 逻辑屏≈1093×614，主窗外框 1036×1325 溢出高度≈679 逻辑；150% 逻辑屏≈911×512，宽度也超 ~125 逻辑像素。**两条路现在都不可接受**。
7. **记住的窗口位置/不裁屏**：`positions` 允许 ±100000（`ui_prefs.py:81-86`），`remember_window_positions` 原样存（`app.py:1013-1024`），仅在 auto_arrange 关时原样恢复（`app.py:1249-1255`）；无 work-area clamp，换分辨率/DPI 后可将面板恢复到屏幕外。prefs 无 geometry/scale 字段；`--ui-theme` 等被 prefs 覆盖（`app.py:67-72`）。
8. **最小低风险方案**：C1 新增纯逻辑 `viewport.py`（work area / dpi awareness 引导 / `--ui-scale` / `--ui-info` / fit 分类 / clamp），保持 100% 默认路径逐像素不变；C2 给 realscreen 主窗加**仅超屏时启用的垂直 scroll host**（8 个 `self.root`→`self.content` 建子点）+ 主窗 geometry 由 work area 约束 + 面板 clamp/小屏 fallback + minsize（或自动 DPI awareness 默认开在 C2，不能早于响应式）；C3 真实 SendInput smoke（UIA 只做窗口级），C4 打包评估 + 30/90/300s soak。
9. **打包**：运行期第三方只有 `unicorn`（57.4 MiB）与 `PIL`（15.1 MiB）；无 capstone/psutil 运行期依赖；stdlib 52.1MiB + tcl 5.3MiB + DLLs 14.4MiB（约 145MiB 未压缩的「Python+Tk+依赖」估计）。**PyInstaller/pywinauto/pyautogui/uiautomation/pywin32 均未安装**（pip show missing），不做发布。首选离线目录 zip（自带 CPython + tkinter/tcl），非 embeddable（**embeddable Windows Python 不带 tkinter/tcl**）；PyInstaller onedir 需另行安装/联网，标注未验证；`--windowed` 要修 `run_ui.py:40` `sys.stdout.reconfigure`（可能 None）。
10. **真实输入/长稳无现成工具**：现有 `_analysis/refs/v35_menu_click_smoke.py:34` 是 `_on_key_click` 直调（非系统输入）；`_analysis/m51_click_probe.py` 是旧版 7 键/6 列（`:24-26,52-62`），需改 13 键/7 列（`app.py:462`）；没有 UI soak 脚本（`_analysis/soak/soak_pytest.py` 是 pytest soak，不是 UI）。

---

## 1. 当前实现事实（已读 + 行号）

### 1.1 main_size / 窗口尺寸
- `run_ui.py:215`：realscreen 专用 `app_kwargs = {"key_order": REALSCREEN_KEY_ORDER, "key_box": (640,132), "main_size": (1034,1293)}`；其它模式不传。注释自述 1034 宽下 max reqheight=1293（v34.1）。
- `TkApp.__init__`：`:50-55` 归一化 main_size；`:146-147` `root.geometry("%dx%d")` 在 `_build`+主题之后。客户区尺寸，未带 `+x+y`；其它模式 `None` 走 Tk 自动尺寸。
- 没有 `minsize`/`maxsize`、没有滚动容器（grep `k3ii/` 0 命中）；`--screenshot` 用 `GetClientRect`+`ClientToScreen` 截客户区（`run_ui.py:276-310`）。
- 屏幕尺寸：`app.py:1304-1307` 读取 `winfo_rootx/rooty/width/height` 与 `winfo_screenwidth/screenheight`（无 work area API）。

### 1.2 主窗纵向预算（100%，1034 宽，hidden Tk 实测 reqheight）
| 段 | reqh 100% | 备注 |
|---|---:|---|
| bar | 30 | 6 按钮 + 状态 |
| screen_canvas | 322 | 480×320 + 边框 |
| caption_label | 22 | **无 wraplength** |
| key_canvas | 132 | 13 键 two rows，`_draw_keys` `app.py:462` columns=7 |
| help_frame | 345 | 最长页 379—346（随页变）；wraplength=760 `app.py:480` |
| dial_frame | 173 | 两轮盘 112×112 `app.py:529-564` |
| param_frame | 200 | ttk.Notebook 5 组 16 项 `app.py:788-831` |
| 合计 reqheight | 1276（最长 1310） | v34 时 max 1293；P2 menu root 现 1310 |

映射实测：`root.geometry('1034x696')`（≈1366×768 扣标题/任务栏后客户区）→ bar 8–38、screen 46–368、caption 370–392、keys 400–532、help 542–696 被压到 154（req 345），**dial mapped=0；params mapped=0**。
1034×1293 + menu root：help 542–921（379）、dial 925–1098、params 1104–1287 高度 183（req 200）；`root.winfo_reqheight=1310`、`root.winfo_reqwidth=1240`，`caption_label.winfo_reqwidth=1220`（>1034）。

### 1.3 三面板 + 自动整理
- 状态：`window_layout.py:14-21` `WINDOW_ORDER=(float,body,controls)`、`WINDOW_BASE_SIZES`（480×320 / 640×210 / 520×600）、`SCALES=(1,2)` 只给 float；`WindowLayout` `:39-136` open/pin/scale/snapshot。
- 打开：CLI `--float-monitor/--body-window/--controls-window` `run_ui.py:125-130,227-232` → `app.open_panel` `app.py:1213-1267`（`_ensure_panel` `:1189-1211`）。面板 `size_hint()` 用动态 `winfo_reqwidth/height + (2,32)`（`panels.py:157-169,508-518`，`controls_panel.py:384-394`）；实际外框 v33=515×440 / 790×312 / 587×658（v24–v33 验收 §3.2 第 56 行）。
- 排布：`arrange_panels` `app.py:1297-1339` 读 anchor+screen；gap 8→3、margin 4→2 收紧；`arrange_positions` `window_layout.py:139-202`：右列→左列→下方→兜底。**无 work area**。
- 自动：`auto_arrange` 默认 true（`app.py:105`）；`--no-auto-arrange`→FALSE 否则 None 交 prefs（`run_ui.py:225`）；开面板 `:1256-1262` arrange+after(350)；root `<Configure>` `:1147-1162` 160ms debounce→`_debounced_arrange`；关掉后 `:1249-1255` 只按 `_window_positions` 恢复；`remember_window_positions` `:1000-1037`（手动「记住窗口位置」）；全部开/关 `:959-998`，手动整理 `:939-946`。
- prefs 恢复：`:148-160` 先 `open_panel(arrange=False)`，`_restoring_prefs` 抑制写，再 `after(350,_delayed_arrange)`；`_window_positions` 来源 `ui_prefs.py` `positions`。

### 1.4 --ui-theme / --prefs 顺序（关键：prefs 优先）
- 5 主题 origin/daylight/nordic/midnight/forest：`run_ui.py:137-138`、`ui_theme.py:57-65`；`TkApp` 归一/映射 `app.py:109-112`，初装 `:145`，F9→`cycle_ui_theme` `:915-937`（递归 `remap_widget_tree` `ui_theme.py:113-166`，`_ui_theme_skip` 的 body 画布不重着色）；只改 Tk，不改 PIL 示意屏；prefs 存 `ui_theme`。
- `--prefs-file` `run_ui.py:133-134` → `TkApp.__init__` `:62-72`：load 成功时无条件覆盖 `ui_theme/body_theme/body_face`（**即使同时给 `--ui-theme` 也被 prefs 盖过**）；`auto_arrange` 仅在 CLI None（未给 `--no-auto-arrange`）时取 prefs；positions 取 prefs。`_restoring_prefs` 防写回；变化/close 时 `_save_ui_prefs` `:1059-1070`；`ui_prefs.py:21-35` 白名单字段、`:38-116` sanitize（坏字段回退+warnings）、`:146-163` 原子写。prefs 无窗口尺寸/scale/monitor 字段。
- 测试约束：`tests/test_ui_realscreen.py:246-251` 静态断言 run_ui 文本含 `"main_size": (1034, 1293)`；`test_ui_window_layout.py:98-167`、`test_ui_panels.py:34-43`（_FakeRoot 固定 2560×1440）、`:232-267` 只测 2560×1440；`test_ui_window_actions.py:106-111` 静态 flag 断言；`test_ui_ui_prefs_app.py:94-101` 静态 wiring。改 main_size/工作区注意这些。

## 2. 分阶段最小方案（C1→C4）

### C1（低风险，先落地）：viewport 纯逻辑 + DPI/缩放诊断 + work area
- 新 `k3ii/ui/viewport.py`（无 Tk 依赖可单测）：`get_work_area()`（Win32 `SystemParametersInfoW(SPI_GETWORKAREA)`，失败回退 screen；返回 (l,t,r,b)）；`dpi_scale(root)`=round(`winfo_fpixels('1i')/96`,2) 或 `tk scaling/(96/72)`；`resolve_ui_scale(cli, dpi)`（`auto`→dpi；显式 0.75–2.0）；`classify_window(work, design=(1034,1293), chrome=(16,40))` → `full|compact`；`fit_rect(work, design, chrome)`；`clamp_window_rect(rect, work)`。
- 新 `--ui-scale {auto|0.75..2.0}`（默认 auto；在 `tk.Tk()` 后、`_build` 前 `root.tk.call('tk','scaling', 96/72*eff)`）；新 `--ui-info`（不开窗打印 JSON：screen/workarea、awareness、Tk scaling、dpi_scale、ui_scale、分类、预测 geometry；不写文件）。可选 `--sim-workarea WxH` 仅测试/截图用（标 simulated）。
- 新 `k3ii/ui/dpi.py`：在第一次 `tk.Tk()` 前调 `SetProcessDpiAwarenessContext(-4)`（本机实测返回 1；fallback `shcore.SetProcessDpiAwareness(2)`→`SetProcessDPIAware`）。**建议先给 C2 ready 后再默认开**（否则 125/150 下 reqheight 1409/1739 仍 > 锁的 1293，会更糟）；C1 可将帮助改为 opt-in/env+记录。
- 改 `app.arrange_panels`（`:1304-1307`）：screen→work area（保留 API 注入；fake root 无 workarea 时回退 screen 以保旧测试）；`arrange_positions` 尾兜底增加 work-area clamp；`remember/restore positions` `:1013-1024,:1249-1255` 用 clamp；若新建/恢复的 rect 超界给状态栏提示。
- 测试（新 `tests/test_ui_viewport.py`）：纯函数边界（2560×1440→full；1366×768/1280×720→compact；working area<screen 时 fit 高度≤work_h-chrome；越界 position clamp 到 work 内；scale resolve invalid 报错；`--ui-scale`/`--ui-info` 静态 wiring）。不要动旧 `main_size` 字面（旧 test 仍过）。
- DoD C1：100% 2560×1440 默认几何/截图不变；workarea 1392 被采用后底部不再压任务栏（改旧断言 `1436<=1440`→`<=1392` 或注入 fake workarea）；无新增依赖。

### C2（响应式主体）：超屏时垂直滚动 + 小屏策略
- 仅在 `classify_window`=compact 时：在 root 内建 `Canvas+Scrollbar`，`self.content=tk.Frame(canvas)`，8 个父级建子点从 `self.root`→`self.content`（`app.py:180-223` 的 bar/screen/caption/keys；`:229` body_canvas；`:474` help_frame；`:519` dial_frame；`:788` param_frame）。`<Configure>` 设 scrollregion/window width；`<MouseWheel>` `yview_scroll`。full 模式不建 scroll（默认像素/截图不变）。
- 初始 geometry：`w=min(1034, work_w-2m)`；`h=min(1293, work_h-chrome-m)`（chrome 用实测 `winfo_rooty()-winfo_y()`，初值 40*scale 可）；并把 top-left 放 work 内 `(m, m)`（当前 `geometry` 无 +x+y，Windows 可把它放得部分出屏）。`minsize` 设自适应下限（如 800×480；work 更小时 clamp）。
- 小屏面板：`arrange_positions` 不越界；若空间不足——`float/body/controls` 可**允许覆盖主窗**但保持在 work 内、互不重叠（文档写明）；若都放不下用 cascade（每次 +24px）保证都在 work；`arrange_panels` 在 compact 下优先从上到下排，且窗口全部入 work。不要假装小屏 4 窗不重叠（面积不够：四窗外框合计已>1366×768 工作区）。
- 验证：新 hidden-Tk smoke（stub Session）模拟 work=(1366,728)/(1280,680) + `--ui-scale` 1.25/1.5：assert `root.winfo_height()+chrome <= work_h`、`scrollregion` 覆盖全内容、底端 `yview_moveto(1)` 后 params 可见；`--ui-info` 分类。旧全屏 2560×1440 截图逐字节对照。
- 截图（如实标 simulated/实拍）：`docs/images/k3ii-v35-c1-100-main.png`、`-c2-1366x768-scale100.png`、`-c2-1280x720-scale100.png`、`-c2-1366x768-scale125.png`、`-c2-1366x768-scale150.png`、`-c2-1280x720-scale150.png`、四窗小屏一张（`--sim-workarea` 或原图+记录）。本机只有 96DPI 单屏 2560×1440，**`--ui-scale` 是 Tk scaling 模拟，不等价真实 OS DPI**；标注“simulated UI scale”，真实 125/150 需另一台/VM 验证。
- DoD C2：四窗在各模拟条件可开、窗口 wholly in work、无裁关键键；scroll 能到 params；full 模式旧截图 hash 像素不变；新增 tests；全量 gate。

### C3（真实输入 smoke，独立脚本，不进 gate 的稳定性路径）
- 新 `_analysis/refs/ui_realinput_smoke.py`（或 `scripts/`）：subprocess 起真实 `run_ui.py --realscreen --auto`（或 `--ui-theme forest`），`EnumWindows` 找 main（title `DEFAULT_TITLE`，`app.py:35`）；`EnumChildWindows` 找 `TkChild` 且 client=640×132 的 key canvas（沿用 `m51_click_probe.py:40-49`，但 **13 键/7 列**，用 `k3ii.ui.layout.grid_rects(13,(0,0,640,132),columns=7,gap=6,pad=6)`，由 `keylabels.REALSCREEN_KEY_ORDER` 映射，不再硬编码 7 键/6 列）。
- 输入用 `user32.SendInput`（定义 INPUT/MOUSEINPUT，`MOUSEEVENTF_LEFTDOWN/UP`；`SetCursorPos` 到中心后先 `GetCursorPos` 核对）；每次点击前沿用 `WindowFromPoint+GetAncestor(GA_ROOT)==main` + `GetForegroundWindow()==main` guard（`m51:65-83,148-156`），不通过就 SKIP（非假 PASS）。点击坐标：key canvas 窗口 rect + 格子中心（不是屏幕猜点）。已有 `mouse_event` 只作 legacy fallback。
- UIA：本机无 pywinauto/comtypes/uiautomation/pywin32；Windows PowerShell 5.1 的 `UIAutomationClient` 程序集存在（已检）。UIA 只能做窗口级：找 Name=主标题、BoundingRectangle、IsEnabled、WindowPattern.Close（Tk 子控件不暴露 UIA，别声称能点 canvas 子键）。用 PowerShell UIA 辅助脚本做窗口/标题/边界二验。
- 路径/断言：从 `_analysis/frame_realscreen.png`（`RealStatusSource.png_path`；`--auto` 每 1.5s 写，`app.py:1511-1539`）读 sha256：初始 status hash → 真点 MENU(KEY90) → 等 hash 变成 menu → 4WD → 4WOK（可验子菜单 hash）→ 4WL 跨页 → KEY90 退出；每次等到 hash 稳定、超时 fail 并报窗口 bounds/guard 原因。可再验 4WOK/4WD 后返回 status 的 hash 跟初始一致。
- 测试：纯几何/键顺序（13 键 7+6 全在 640×132）、guard 判定、hash 状态机用假数据的单测（可在 pytest）；真实 SendInput smoke 由人工/脚本手动运行并归档 `_analysis/m109_*`，不塞进无头 gate（需前台桌面，易 flaky）。

### C4（打包评估 + 30/90/300s UI soak）
- 打包见 §3；soak 设计见 §4。先做 `--ui-info` 诊断（startup 命令行/依赖/资产）；不发布。

## 3. 便携分发评估（只检查，不安装）

- 运行期第三方导入（AST 扫 `k3ii/`+`run_ui.py`+`run_demo.py`）：仅 **PIL、unicorn**；stdlib 用 argparse/atexit/collections/ctypes/dataclasses/hashlib/json/math/mmap/os/pathlib/queue/re/struct/sys/threading/time/tkinter/weakref/zlib。**capstone（8.6MiB）与 psutil（0.6MiB）不是运行期依赖**（只 _analysis/tests）。
- 本机 Python 3.13.12 64-bit：`unicorn 2.1.4` 目录 57.4MiB；`Pillow 12.1.1` 15.1MiB；stdlib 52.1MiB、tcl 5.3MiB、DLLs 14.4MiB（含 tk86t/_tkinter）；合计约 145MiB 未压缩（估算，不打包）。
- 资产：`_analysis/p0_image.bin` 16,838,656 B：**必需**（`run_ui.py:162-165` 缺→exit 2；`session.py:112-115,129-130` 也缺→SessionError）。`_checkpoints/boot.k3s` 859,973B：**可选**；缺→`have_ckpt=False`→`session.boot('cold')`（`run_ui.py:172-179`），default source → `StatePanelSource`（`screen.py:124-128`），realscreen 仍可用。`_checkpoints/` 其它文件可省（2.7MB whole dir）。`_analysis/atlas/glyphs.bin` 41,824B：**可选**（缺失回退现场绘制/慢，`glyph_atlas.py:201-202`，git 已入库）；带上。`_analysis/refs/k-3-2.pdf` 9.62MB：**仅手册依据/非运行期**（grep 代码无读取；仅注释）；不带。`docs/`、`tests/`、`_ghidra*`、`_research`、`_analysis/refs`（207MB）全部不带。`_analysis/frame_*.png` 生成产物不随包。
- 字体：**无仓库字体文件**。realscreen PIL 用 `%WINDIR%\Fonts\arialbd.ttf/segoeuib.ttf/arial.ttf`，缺→PIL 默认 bitmap（`realscreen.py:320-330`）；Tk 的 Microsoft YaHei UI 也是系统字体。**不可把 Windows 字体打进包**（许可），非 Windows 不支持（PIL 路径硬编码 WINDIR）。
- **PyInstaller：未安装**（pip show 未找到；`python -m PyInstaller` 无）；pip 缓存未见 pyinstaller；网络/安装未做。**无法声称可构建**。若以后要试：推荐 onedir（非 onefile），`collect_all unicorn` + tkinter hook + PIL hook；版本应选支持 Python3.13 的 PyInstaller（未验证），并实测 unicorn 的 DLL（ucrt/vcruntime）与 Tcl/Tk 数据目录。风险：体积 100MB+、杀软对 Unicorn native DLL 误报、无签名/无更新、onefile 解包慢/TEMP 问题。
- **更稳的立即可行路线：离线便携目录+zip**：拷贝 CPython 3.13（从本机安装或官方 zip；**官方 Windows embeddable zip 不含 tkinter/Tcl/Tk，不能直接用**，要另拷 `Lib/tkinter`、`DLLs/_tkinter.pyd,tcl86t.dll,tk86t.dll`、`tcl/` 目录），自带 `unicorn`+`PIL` 到本地 site-packages（或打包 wheel 离线安装），带 `k3ii/`、`run_ui.py`、`_analysis/p0_image.bin`、`_analysis/atlas/glyphs.bin`、`_checkpoints/boot.k3s`；`run_ui.cmd`：`"%~dp0python\python.exe" "%~dp0run_ui.py" --realscreen %*`。需解决：`run_ui.py:42` ROOT=脚本目录（目录布局要保 `_analysis`/`_checkpoints` 相对 ROOT）、打包时若用 onedir `__file__` 改 `sys._MEIPASS` 会找不到资产（建议外置资产根 `K3II_ASSET_ROOT`）。
- 构建/检查脚本（C4 建议，不本次实现）：`tools/build_portable.py`/`.ps1` 做白名单复制+size/sha256 清单+`--ui-info` 冒烟；`docs/…portable.md` 记录体积、来源/许可（PSF、Unicorn BSD?、Pillow HPND、Tk/Tcl BSD-style，需核对实际 LICENSE 文件），**不发布**。
- `run_ui.py:40` 的 `sys.stdout.reconfigure(encoding="utf-8")` 无 None guard；`--windowed`（pythonw/PyInstaller noconsole）`sys.stdout` 可能 None → 需 `if sys.stdout is not None:`（另 print 也要小心）。打包前必须模拟无控制台启动。

## 4. 30/90/300s UI soak 最小脚本设计（只设计，未跑长稳）

- 现状：无 UI soak 脚本（`_analysis/soak/soak_pytest.py` 是 pytest soak；v33 的 90/300s 是人工 CUA 记录，见验收第 55-58 行：bounds main(111,104,1036,1240) 等、WorkingSet≈201MB、CPU 3.08→32.59s；数据只是历史，不是可重复工具）。`psutil` 装在环境但不是运行期依赖 → 用 ctypes。
- 新 `_analysis/refs/ui_soak.py`（stdlib+ctypes+PIL，可在 `--dry-run/--self-test` 下秒完）：`--seconds {30,90,300}`, `--interval 5`, `--out DIR`, `--no-all-panels`, `--theme forest`, `--ui-scale`, 可 `--sim-workarea`。
  - 启动：`subprocess.Popen([python, run_ui.py, '--realscreen','--auto','--ui-theme','forest', '--float-monitor','--body-window','--controls-window', ...], stdout/stderr→文件)`；等窗口出现（EnumWindows title 匹配：main `PENTAX K-3 II 固件模拟器 · 虚拟界面`、`浮动屏幕`、`机身窗`、`控制窗`，来自 app.py:35/panels.py:28,278/controls_panel.py:23）。
  - 每 tick：进程存活；`EnumWindows` 计数=4（且各窗口可见）；`GetWindowRect` + `ClientToScreen`（或 DWM extended frame）记录 bounds，检查 `x>=0,y>=0,x+w<=work_w,y+h<=work_h`；对照 baseline（启动后 5s warmup 快照）容差≤2px；`GetProcessMemoryInfo`（`WorkingSetSize/PeakWorkingSetSize/PrivateUsage`）+`GetProcessTimes` CPU + `GetProcessHandleCount`/`GetGuiResources`；检查 auto 未停：`_analysis/frame_realscreen.png` mtime 更新间隔 ≤5s，记录更新次数（它由 `_auto_step` 的 capture 写出 → `app.py:1511-1539`，若 `last_run_error` 置 0 停自动会在 status 显示；mtime 停即可检测）。
  - 菜单可操作：在 mid-run（如 15s/45s）用 §C3 的 SendInput 点 MENU(KEY90)，等 frame hash 变 menu → 4WD → 4WOK → KEY90 退出回 status（若 `--auto` 1.5s capture，等 ≤4s；hash 用状态机比较，不依赖内部对象）；把 `--screenshot` 或 PIL 截图另存。失败记原因，不重试掩盖。
  - 收尾：`WM_CLOSE`/terminate 用正常关闭；写 JSON（schema `ui-soak-v1`）：ts、cmd、screen/workarea、dpi、baseline+末次 bounds、min/max/趋势 memory、CPU user/kernel、handle/GDI、auto_updates、hash 跳变次数、errors、pass/fail 原因；文本日志。
  - Pass 判据（建议）：进程全程存活；四窗可见且 bounds 稳定（无 ±2px 漂移）并全在 workarea；auto frame mtime 连续更新（最大 gap<5s，无 stall）；菜单 hash 状态机完成；WorkingSet 从 warmup 后到结束增长 <32MB 且末段不单调暴涨；CPU 不占满核（<50% 单核平均，记录值）。失败如实记录（AV 噪声：v35 尚无 AV 数据，不预设阈值）。
  - 阶段：先 30s（同脚本冒烟）→90s→300s（串行/等空闲桌面）；不跟 goal/gate 同时跑；不改代码；产物 `_analysis/ui_soak_30.json|.txt` 等。

## 5. DoD / 风险 / 未决

- C1 DoD：新 viewport 单测全绿；`--ui-info` 在 100% 2560×1440 报 full 且实际 window geometry 与旧一致；`arrange_panels` 用 work area 后无 44px 任务栏覆盖；既有 `main_size` 静态测试仍过（保持字面）。风险：改默认 geometry 可能改旧截图坐标；用 fake root 兼容 + 注入 work area 避免破坏 `test_ui_panels.py` 的 1436 断言（需同步改断言）。
- C2 DoD：100% full 旧像素/旧截图一致；compact 下窗口 wholly in work、scroll 能触达 params/dials；四窗小屏均可见；hidden Tk smoke + 实际截图；`--ui-scale` 1.25/1.5 下无关键控件被裁；**诚实标注 `--ui-scale` 只是模拟**，真实 DPI 未在本机验证。风险：scroll host 改 8 个父级可影响 pack/主题重着色（theme 递归仍可）；minsize 与 compact fit 冲突；125/150 req width/help wrap 会改变阅读（wraplength 760 固定，建议派生 `min(760, work_w-…)`）。
- C3 DoD：真 SendInput smoke 在真实可见窗口走通 MENU→4WD→4WOK 路径且 hash 状态变化；guard/SKIP 记录；UIA 窗口级验证；旧 hidden smoke 仍在；不会强依赖前台时误报 PASS。风险：前台焦点/桌面锁、CUA 超时（历史）→ 必须有 SKIP/失败退出码，不能把模拟/直调当真实输入。
- C4 DoD：打包评估文档（体积/许可/asset 必选表/PyInstaller 未安装事实）；构建脚本设计+`--ui-info`；soak 脚本 `--self-test`（秒级）通过；30s 实测后 90/300s（未做之前不写通过）；不发布。
- 未决：真实 125%/150% DPI 屏不可得（本机 only 96DPI 2560×1440）；任务栏实际高度随系统，上述 1392 是本机实测；100% 默认下任何布局改动应做像素/截图回归；`caption_label` menu root reqw 1220 → 建议 C1 先加 `wraplength=1034-20` 或截断+省略号（会改变 caption 视觉，需测试）。

## 6. 已读文件清单（复核入口）
- 核心：`run_ui.py`(全 313 行)、`k3ii/ui/app.py`(全 1682 行)、`window_layout.py`(219)、`controls_panel.py`(401)、`body_view.py`(54)、`ui_prefs.py`(167)、`ui_theme.py`(206)、`layout.py`(116)、`panels.py`(关键 68-260/500-555)、`realscreen.py`(关键 320-380,1770-1990)、`screen.py`(84-153)、`session.py`(全 293)、`glyph_atlas.py` 201-202。
- 测试：`test_ui_realscreen.py` 235-275、`test_ui_window_layout.py` 全 167、`test_ui_panels.py` 1-120/195-267、`test_ui_window_actions.py` 1-120、`test_ui_ui_prefs_app.py` 80-160、`test_ui_ui_theme_app.py`、`test_ui_controls_panel.py`、`test_ui_body_view.py`、`test_ui_ui_prefs.py`、`test_ui_layout.py`、`test_soak_tool.py`。
- 文档/脚本：`docs/PENTAX-K3II-长期自主完善计划-v35.0-2026-12-19.md` 54-59；`docs/…最终验收-v24-v33…md` 55-58；`_analysis/m104_v34_1_width_freeze.md` 23-26,43-49；`_analysis/m108_v35_menu_p2.md`；`_analysis/refs/v34_measure_heights_1034.py`；`_analysis/refs/v35_menu_click_smoke.py`；`_analysis/m51_click_probe.py`；`_analysis/soak/soak_pytest.py`。
- 本轮只读探针要点：`GetSystemMetrics=2560×1440`；`GetDpiForSystem=96`、`GetDpiForWindow=96`；Tk 8.6.15 `scaling=1.3339898`、`fpixels1i=96.047`；`GetProcessDpiAwareness` before/after Tk=0/0；`SPI_GETWORKAREA=(0,0,2560,1392)`；`SetProcessDpiAwarenessContext(-4)`→1 且 Tk 正常；hidden Tk（stub Session）req 表与 1034×696 / 1034×1293 实际 map 表见 §1.2；`arrange_positions` 模拟见表 §0.5。
