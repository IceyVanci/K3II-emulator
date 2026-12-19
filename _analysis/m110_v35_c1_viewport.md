# m110 · v35.0 Phase C1：宿主视口纯逻辑（viewport.py）+ Win32 工作区/DPI 诊断 + `run_ui --ui-info`

> 2026-12-20 01:29 本机起；基线 `aab963a`（Phase B 收口）。性质：宿主诊断/纯逻辑；不改固件/镜像/检查点/引擎/示意屏像素；**C1 尚未改变真实窗口大小/布局**（响应式适配在 C2）。
> 初轮提交 `d8cf23c`；reviewer-v35-c1 报告见 `_analysis/m110_review_v35_c1.md`（0 Blocker / 2 Major / 6 Minor / 5 Nit）。本轮已修 M1/M2 与小项，最终收据见 §6。

## 1. 目标与范围

- Phase C 计划第 1 项：为 `main_size` 增加 DPI/屏幕工作区感知与安全适配基础。m109 侦察显示：主窗硬锁 1034×1293；`arrange_panels` 用 `winfo_screenheight` 全屏 1440 而非工作区 1392（任务栏 48px）；fake/小屏 fallback 只验非负不验工作区；无 DPI 感知；尚无安全可测的视口算法。
- C1 交付：新纯逻辑/只读系统探针模块 `k3ii/ui/viewport.py`；`run_ui.py --ui-info [--sim-workarea WxH]` 只读诊断（不建窗/不碰镜像/检查点）；`k3ii/ui/__init__.py` 惰性导出使诊断链不加载 unicorn/Tk/PIL/session；新 `tests/test_ui_viewport.py` 10 tests；不改变旧窗口几何/像素/布局。
- C2 将接入：主窗 fit/compact 滚动、`--ui-scale` CLI 与 Tk scaling、`arrange_panels` 工作区安全打包、恢复位置 clamp、小屏 hidden Tk 实测/截图。

## 2. 实现（reviewer 修复后）

- `k3ii/ui/viewport.py`（仅 import ctypes/math/os/sys；AST 测试锁定）：
  - 常量：`VIEWPORT_SCHEMA='ui-viewport-v1'`、`DEFAULT_SCREEN=(2560,1440)`、`DESIGN_MAIN=(1034,1293)`、`MAIN_CHROME=(16,40)`（宽 16 已计入）、`VIEW_MARGIN=8`、`VIEW_FULL='full'`、`VIEW_COMPACT='compact'`、`UI_SCALE_DEFAULT='auto'`、`UI_SCALE_MIN=0.75`、`UI_SCALE_MAX=2.0`（无 UI_SCALE_RANGE）。
  - `_probe_screen_size()` / `get_screen_size()`：Win32 `GetSystemMetrics(0/1)`；失败回退 DEFAULT_SCREEN；`_probe_*` 返回来源 `win32/fallback`。
  - `_probe_work_area()` / `get_work_area(screen=None)`：Win32 `SystemParametersInfoW(SPI_GETWORKAREA=0x0030)`（真实工作区须≥320×240，否则回退）→ `(left,top,w,h)`；本机实测 `(0,0,2560,1392)`；来源 win32/fallback。
  - `get_dpi_ratio(root=None)`：root.winfo_fpixels('1i')/96 优先，否则 Win32 `GetDpiForSystem()/96`，否则 1.0；夹取 0.5–4.0（测试用关系式，不写死 96DPI=1.0）。
  - `resolve_ui_scale(spec='auto', dpi_ratio=1.0)`：auto/None/'' → dpi_ratio 夹到 0.75–2.0 并保留 2 位；显式数字须为有限值且在范围，`round(v,2)`（docstring 明示）；NaN/inf/越界/非数字抛 ValueError。
  - `classify_viewport`：**`full` 当且仅当 `dw+cw+2m<=w` 且 `dh+ch+2m<=h`**（cw=16,ch=40）；full 边界 **1066×1349**。
  - `fit_main_size`：`(min(1034, w-16-2m), min(1293, h-40-2m))`，不放大；极小工作区下限 1。
  - `_integer`/`_as_int_pair`/`_chrome_dims`/`_margin`：严格整数校验（拒绝 bool、NaN/非整 float；顶层 str/bytes/dict/None 拒绝；数字字符串元素保留兼容）；chrome/margin 非法统一 ValueError、非负校验。
  - `normalize_work_area`：支持 `(w,h)`/`(left,top,w,h)`（非顶层字符串序列）；`parse_sim_workarea`：`WxH`（兼容 ×/X，至少 320×240）→ `(0,0,W,H)`。
  - `clamp_point(x,y,w,h,work_area,margin)`：窗口轴尺寸≤工作区时用有效留白 `min(margin,(avail-size)//2)`，保证整窗在工作区内；仅当窗口轴>工作区时贴工作区左/上缘 (l/t) 并保留溢出事实。`clamp_positions` 支持 dict/列表 sizes，未知 id 跳过。
  - `work_area_for_root(root)`：显式 `work_area_override`/`work_area` 优先；真 Tk root（有 tk/winfo_id）读 Win32 工作区；fake root 回退整屏。
  - `viewport_info(root=None, ui_scale='auto', simulated_workarea=None)`：返回 schema/platform/screen/screen_source/work_area/work_area_source/dpi_ratio/ui_scale/ui_scale_effective/design_main/chrome/margin/viewport_class/fit_main/simulated；来源值 win32/fallback/root/root_override/screen_fallback/simulated。
- `run_ui.py`：新增 `--ui-info`（在导入 TkApp、实例化/启动 EmulatorSession、检查镜像/检查点之前返回；不建窗、不启动引擎、不读镜像；**包初始化也被解耦**）与 `--sim-workarea WxH`（仅与 `--ui-info` 联用；输出 simulated:true）。**空串 `--sim-workarea=` 与非法/孤立参数退出码 2**（`is not None` 判断）。docstring/`--help` 同步。
- `k3ii/ui/__init__.py`（M2 修，PEP 562 `__getattr__` 惰性导出）：`from k3ii.ui.viewport import ...` 不再连带加载 input/screen/session/unicorn；`from k3ii.ui import EmulatorSession, SessionError` 等旧导入按需加载并缓存，`test_ui_session` 等保持。运行时审计证实 `--ui-info` 后 `tkinter/PIL/unicorn/k3ii.ui.session/k3ii.ui.input/k3ii.ui.app` 均不在 `sys.modules`；旧 EmulatorSession 导入后未必加载 unicorn（只断言符号可用）。
- **C1 没有 `--ui-scale` CLI**（`run_ui --ui-scale` 会 argparse exit 2）；仅 `resolve_ui_scale()` API 与 `viewport_info(ui_scale=...)` 诊断字段；C2 再新增 CLI 并应用 Tk scaling/尺寸。

## 3. 实测诊断（本机只读）

- 实际：`screen=[2560,1440]`、`screen_source=win32`、`work_area=[0,0,2560,1392]`、`work_area_source=win32`、`dpi_ratio=1.0`、`ui_scale_effective=1.0`、`viewport_class='full'`、`fit_main=[1034,1293]`、`simulated=false`；100% 下设计主窗不放大/不缩小，C2 接入前窗口行为不变。
- 模拟 1366×728：`work_area=[0,0,1366,728]`、`work_area_source=simulated`、`viewport_class='compact'`、`fit_main=[1034,672]`、`simulated=true`（screen 仍报真实 2560×1440，不伪造屏幕）。
- 修订后纯函数推演（含窗框宽 16）：1920×1080→compact/(1034,1024)；1280×720→compact/(1034,664)；1024×768→compact/(992,712)；800×600→compact/(768,544)；320×240→compact/(288,184)；full 边界 **1066×1349**；1065×1349 或 1066×1348 → compact；1050×1349→compact/fit (1018,1293)。
- 诚实口径：`--sim-workarea` 是显式模拟（simulated:true/work_area_source=simulated），不等价真实 125%/150% DPI 屏；C1 未把 scale 应用于 Tk。

## 4. 测试

- 新 `tests/test_ui_viewport.py` **10 tests**：chrome 宽 full/fit 边界（1066×1349）；fit 多场景不越界；resolve auto/显式/round/非法；parse/normalize 严格校验；clamp 边界（能放入但放不下双留白、超界贴左/上、偏移）；work_area_for_root fake/override/host probe；viewport_info 来源字段/DPI 关系式/root 路径；viewport AST 无依赖；包惰性导出（viewport 后无 unicorn/Tk/PIL/session；旧 EmulatorSession/SessionError 导入仍可用）；CLI 无资产隔离（run_ui 复制到无 `_analysis`/无 `_checkpoints` 的临时目录仍 rc0）+ 运行时 `sys.modules`/audit hook（无 tkinter/PIL/unicorn/session/input/TkApp，不 open 镜像/检查点/帧文件）+ 空/非法/孤立退出码 2 + `--help`。
- 计数（修订后）：collect **658**（648+10）；源 `def test_` **644**；20 UI focused 文件（19 + viewport）**166 passed**（最终实跑为准）。
- 测试自修：初版 clamp_positions 期望 controls y=300 错（最大 62，已改）；chrome 宽漏计（按 1066×1349/992 等重写）；audit JSON 用 rindex('{') 误取内层 `{`（改整段 loads）；lazy 后 EmulatorSession 导入未必含 unicorn（只断言旧符号可用）。

## 5. 问题/风险/下一步

- reviewer-v35-c1 修复项：M1 chrome 宽（已修+测试）；M2 导入链（解耦 + 隔离/audit 测试）；m1 clamp（已修+边界测试）；m2 空 sim（已修+测试）；m3 文档（已改）；m4 严格校验（已修+测试）；m5 无资产/导入审计（已加）；m6 DPI 关系式（已改）；N1/N2/N4 同步（UI_SCALE_MIN/MAX、来源字段、round doc/error）。C2 注意：fit 返回**客户区**，clamp/outer 需用 client+chrome 或实测 chrome（真实 CUA 外框 1036×1325 vs 客户区1034×1293，估算 16×40 略保守）。
- 未做（C2）：实际窗口几何用工作区；compact 折叠/滚动；`--ui-scale` CLI/Tk scaling；`arrange_panels` 工作区多列/安全回退；恢复位置 clamp；真实 125/150% DPI 屏（不可得，只能模拟并标注）。
- 风险：C2 改 `arrange_panels` 用 1392 工作区后，三面板一列总高 1416–1426 > 1384 可用高度；新纯模块 `panel_layout.py` 已备 2D 打包（右侧 float+controls 一行+body 下方 = 1114×982，或随主窗位置多列），必须完整测试后再接 app。

## 6. 收据

- 初轮提交：`d8cf23c`（9 tests）；初轮 gate HEAD d8cf23c：657 passed/427.86s/四项466.5s/AV149/exit0（`m110_gate_v35_c1.txt`）；初轮 clean-clone/辅助/无字体 177 passed,5 skipped（`_analysis/m110_*_c1.txt`）——**均被下列修订后收据取代**（初轮含 reviewer M1/M2 待修）。
- **修订后提交**：`b28ad24`（v35.0 Phase C1 复核修复；初轮 gate 收据文档由后续 docs-only 提交追加）。
- **修订后全量 gate**（HEAD `b28ad24`，2026-12-20 01:55:02 本机）：`_analysis/m110_gate_c1_final.txt`：**658 passed, 0 skipped, 1 warning in 438.28s**（pytest 439.2s；verify_all 23.3s；verify_lv 12.6s；consistency 0.9s；四项 **476.0s**；AV 噪声 149；wrapper exit 0）。
- **修订后辅助/无字体**（HEAD `b28ad24`）：verify_evening exit0（结论全部通过，`m110_verify_c1_final.txt`）；selfcheck exit0（全部通过，`m110_selfcheck_c1_final.txt`）；demo --fast exit0（`m110_demo_c1_final.txt`）；无字体 **178 passed, 5 skipped in 9.58s** exit0（`m110_nofont_c1_final.txt`；20 UI+session 21 文件）。
- **修订后 clean-clone**（HEAD `b28ad24`，01:56:02–01:57:18）：`_analysis/refs/clean_clone_c1_final.zip` **10,215,045 B**；解包 `F:\gfx100s-emulator\_audit_cleanclone_c1_final` + 2 资产；**tracked 4049 / initial 4051**；collect **658 tests in 2.40s（exit0 3.0s）**；selfcheck OK（3.6s）；focused（20 UI 文件）**166 passed（12.7s）**；fast gate **41.7s**（verify_all 27.1 / verify_lv 13.6 / consistency 0.9；四项 41.6s；exit0）；demo --fast 15.0s exit0；日志 `_analysis/m110_clean_clone_c1_final.txt`。
- **reviewer-v35-c1 addendum（`m110_review_v35_c1.md` §7）**：M1、M2 均闭环；m1–m6 全部闭环；N1/N2 闭环；N4 行为闭环；**未发现新的 Blocker/Major，未发现修复引入的功能回归**。残余 Nit：N6 `resolve_ui_scale` docstring 未写明 round(v,2)；N7 非 dict Mapping/set 仍可迭代、parse_sim 裸 int 接受下划线数字；N5 时点项（收据待回填）由本 §6 实跑闭环。N6/N7 在 C2 轮修复并记录。
