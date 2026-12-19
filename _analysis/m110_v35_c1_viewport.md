# m110 · v35.0 Phase C1：宿主视口纯逻辑（viewport.py）+ Win32 工作区/DPI 诊断 + `run_ui --ui-info`

> 2026-12-20 01:29 本机起；基线 `aab963a`（Phase B 收口）。性质：宿主诊断/纯逻辑；不改固件/镜像/检查点/引擎/示意屏像素；**本轮尚未改变真实窗口大小/布局**（真正的响应式适配在 C2）。

## 1. 目标与范围

- Phase C 计划第 1 项：为 `main_size` 增加 DPI/屏幕工作区感知与安全适配基础。m109 侦察显示：主窗硬锁 1034×1293；`arrange_panels` 用 `winfo_screenheight` 全屏 1440 而非工作区 1392（任务栏 48px）；fake/小屏 fallback 只验非负不验工作区；无 DPI 感知；尚无安全可测的视口算法。
- C1 交付：新纯逻辑/只读系统探针模块 `k3ii/ui/viewport.py`；`run_ui.py --ui-info [--sim-workarea WxH]` 只读诊断（不建窗/不碰镜像/检查点）；新 `tests/test_ui_viewport.py` 9 tests；不改变旧窗口几何/像素/布局。
- C2 将接入：主窗 fit/compact 降级（折叠次要区块或滚动）、`--ui-scale` 实际生效、`arrange_panels` 使用工作区与安全多列/回退、位置 clamp/恢复、小屏截图与 hidden Tk 实测。

## 2. 实现

- `k3ii/ui/viewport.py`（仅 import ctypes/math/os/sys；无 Tk/PIL/unicorn/固件导入，AST 测试锁定）：
  - 常量：`VIEWPORT_SCHEMA='ui-viewport-v1'`、`DEFAULT_SCREEN=(2560,1440)`、`DESIGN_MAIN=(1034,1293)`、`MAIN_CHROME=(16,40)`、`VIEW_MARGIN=8`、`VIEW_FULL='full'`、`VIEW_COMPACT='compact'`、`UI_SCALE_RANGE=(0.75,2.0)`。
  - `get_screen_size()`：Win32 `GetSystemMetrics(0/1)`；失败回退 DEFAULT_SCREEN。
  - `get_work_area(screen=None)`：Win32 `SystemParametersInfoW(SPI_GETWORKAREA=0x0030)` → `(left,top,w,h)`；失败回退 `(0,0,sw,sh)`。只读；本机实测 `(0,0,2560,1392)`。
  - `get_dpi_ratio(root=None)`：root.winfo_fpixels('1i')/96 优先，否则 Win32 `GetDpiForSystem()/96`，否则 1.0；夹取 0.5–4.0。
  - `resolve_ui_scale(spec='auto', dpi_ratio=1.0)`：auto/None → dpi_ratio 夹到 0.75–2.0 并保留 2 位；显式数字须在 0.75–2.0（NaN/inf/越界/非数字抛 ValueError）。
  - `classify_viewport(work_area, design, chrome, margin)`：`full` 当且仅当 `design_w+2m<=w` 且 `design_h+chrome_h+2m<=h`；否则 `compact`。
  - `fit_main_size(work_area, ...)`：`(min(1034, w-2m), min(1293, h-chrome-2m))`，不放大；极小工作区下限 1。
  - `clamp_point(x,y,w,h,work_area,margin)` / `clamp_positions(positions,sizes,work_area,margin)`：把窗口左上角夹到工作区留白内；窗口大于工作区时贴左上（不假装放得下）；支持 dict/列表 sizes，未知 id 跳过。
  - `parse_sim_workarea(text)`：`WxH`（兼容 ×/X，至少 320×240）→ `(0,0,W,H)`；`normalize_work_area` 支持 `(w,h)`/`(left,top,w,h)` 并校验。
  - `work_area_for_root(root)`：显式 `work_area_override`/`work_area` 优先；有 `.tk`+`winfo_id` 的真 Tk root 读 Win32 工作区；fake root（旧测试）回退整屏，保持既有 2560×1440 几何断言不变。
  - `viewport_info(root=None, ui_scale='auto', simulated_workarea=None)`：返回 schema/platform/screen/work_area/dpi_ratio/ui_scale/ui_scale_effective/design_main/chrome/margin/viewport_class/fit_main/simulated。
- `run_ui.py`：新增 `--ui-info`（在导入 TkApp/EmulatorSession、检查镜像之前处理；不建窗、不加载引擎/镜像）与 `--sim-workarea WxH`（仅与 `--ui-info` 联用；输出显式 `simulated:true`）。非法值/孤立 `--sim-workarea` 退出码 2 并给中文错误；docstring 增用法示例；`--help` 增两项。

## 3. 实测诊断（本机 01:29，只读）

- 实际：`screen=[2560,1440]`、`work_area=[0,0,2560,1392]`、`dpi_ratio=1.0`、`ui_scale_effective=1.0`、`viewport_class='full'`、`fit_main=[1034,1293]`、`simulated=false`——与 m109 探针一致；100% 下设计主窗不放大/不缩小，C2 接入前窗口行为完全不变。
- 模拟 1366×728：`work_area=[0,0,1366,728]`、`viewport_class='compact'`、`fit_main=[1034,672]`、`simulated=true`（screen 仍报真实 2560×1440，不伪造屏幕）。
- 纯函数推演：1920×1080→compact/(1034,1024)；1280×720→compact/(1034,664)；1024×768→compact/(1008,712)；800×600→compact/(784,544)；full 边界 1050×1349（恰好设计+留白+窗框），1049×1349 或 1050×1348 转 compact。
- 诚实口径：`--ui-scale` 的值解析/诊断已在 C1 准备，但本机 96DPI/100% 单屏、且尚未把 scale 应用于 Tk（C2 做）；`--sim-workarea` 是显式模拟，不等价真实 125%/150% DPI 屏测试。

## 4. 测试

- 新 `tests/test_ui_viewport.py` **9 tests**：schema/边界分类；fit 多场景与不越界；resolve auto/显式/非法；parse/normalize；clamp point/positions/超界贴左上/偏移工作区；work_area_for_root fake/override/host probe；viewport_info 实际与模拟/root dpi；AST 无 Tk/固件导入；`run_ui --ui-info` 子进程黄金（模拟 1366×728、默认实际、非法/孤立退出码 2、`--help`）。
- 计数：collect **657**（648+9）；源 `def test_` **643**；20 UI focused 文件（19 + viewport）**165 passed in 10.25s**（`-o addopts= -p no:cacheprovider -q`）。
- 测试自修：clamp_positions 测试初版误以为 controls 的 y=300 在界内；controls 高 658，728 工作区最大 y=62 → 按实际断言修正（体现 clamp 生效，不是放宽产品）。
- 旧行为：未改 app.py/realscreen.py/window_layout.py；旧测试套件应保持全过（最终 gate 验证）。

## 5. 问题/风险/下一步

- 未做：实际窗口几何用工作区（C2）；compact 的折叠/滚动（C2）；`--ui-scale` 真正作用 Tk scaling 与窗口尺寸（C2）；面板多列安全布局及恢复位置 clamp（C2）；真实 125/150% DPI 屏（不可得，只能模拟并标注；C2）。
- 风险：C2 修改 `arrange_panels` 使用 1392 工作区后，三面板一列总高 1416–1426 > 1384 可用高度（m109 估算），必须设计多列/安全回退，不能只换变量导致压主窗；`--ui-scale` 放大字体后 reqheight>1293 必须与折叠/滚动配套，不能只设 tk scaling。
- 后续：C2 先做隐藏 Tk 实测（当前 panel size_hint 具体值）、viewer 安全布局，再做真实运行与截图；随后 C3 SendInput smoke、C4 打包评估/soak。

## 6. 收据（最终 gate 后回填）

- 提交：待填（C1 commit）
- 全量 gate：待填（`_analysis/m110_gate_v35_c1.txt`）
- 辅助/无字体：待填
- clean-clone：待填（`_analysis/m110_clean_clone_v35_c1.txt`）
- 独立复核：待填（reviewer-v35-c1）。
