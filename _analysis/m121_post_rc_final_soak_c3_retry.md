# m121 · Post-RC 一小时（3600s）四窗 auto soak 与 C3 前台重试/系统输入审批超时记录

> 2026-12-20 05:51–06:53 本机；基线 clean `ece7b86`（Post-RC 扩展验证提交；代码/测试/doc_guard 同 7f5f9a2 gate）。只做本地长稳复验与一次真实输入重试；**未改产品代码/测试/固件/引擎**；**未发布/未上传/未签名/无 tag/无 remote**。

## 1. 3600s（1 小时）四窗 `--auto` soak（origin，默认 2560×1392）

- 命令：`python tools/ui_soak.py --seconds 3600 --interval 5 --settle 3 --panels --auto --tag auto3600 --out _analysis/soak_v35/ui_soak_3600`（05:51:23–06:51:27；前段证据 m119 的 1800s/forest600/CI full 已完成）。
- **PASS**：720 采样；4 窗×720；alive 全程；`bounds_stable_after_settle=true`；raw GetWindowRect 与 DWM 可见外框均全在 work（`all_bounds_in_workarea=true`、`all_getwindowrect_in_workarea=true`；四窗最终 bounds 与 900s/1800s 同：main[8,8,1050×1332]/float[1061,7,529×447]/body[1061,668,804×319]/controls[1579,7,601×665]）；auto_updates=720、auto_update_samples=720；exit_code=0。
- 资源：WorkingSet 首→末/最高/最低 **197.00→197.87 / 198.48 / 197.00 MiB**；Private 首→末/最高/最低 **167.91→168.11 / 168.77 / 167.68 MiB**；CPUΔ **217.73s**（≈6.0% 单核时间）；GDI 204–210；句柄 初始639 → 628 → … → 540（min539 / max639；**启动首样较高后回落并在 ~540 平台，不是增长**）。
- 趋势抽样：WS t0 197.0 → t300 198.30 → t600 198.38 → t900–1800 198.39–198.44 → t2100–3300 197.83–197.94；Private 波动 167.68–168.77；无单调爬升/无句柄或 GDI 增长。
- 产物（入库）：`_analysis/soak_v35/ui_soak_3600.json`（2,081,675B；新 schema 含 `visible_bounds` 与 raw `bounds`）、`ui_soak_3600.csv`（386,607B）、`ui_soak_3600.log`（1,355B）。
- 解读与边界：本机 1 小时四窗 auto 下内存/句柄/GDI/bounds/自动抓帧持续稳定；模型仅本机/默认工作区/当天 origin 主题/`--auto`，启动绝对内存较 1800s 那轮基线约 +4MiB（跨进程运行基线差异；同一轮内波动 <1.5MiB），不将多轮绝对基线直接合并；不证明更长时间/其他主题组合/真实菜单点击/真实 DPI 无泄漏；C3 仍未验证真实输入。

## 2. C3 真实输入再次尝试（一次；未绕过；仍未能验证系统鼠标）

- 新起本次自建可见探针 `tools/real_input_probe.py --seconds 90 --log _analysis/real_input_probe_retry.log`（stub Session/Bridge + 真实可见 TkApp 1034×1293，只测输入→宿主 Tk/RealStatusSource，非固件/非真机）；日志入库 `_analysis/m121_c3_retry.log`。
- **CUA getCapabilities**：Windows，`sessionLocked=false`，`accessibility/screenRecording=true`，`systemInput=true`。
- **激活**：`pyapp.activate()` 返回 `{dispatched:true, foregroundChanged:false}`；随后只读 Win32 `GetForegroundWindow()` 实测前景 hwnd `6686986`（pid 4108、class `TkTopLevel`、title `PENTAX K-3 II 固件模拟器 · 虚拟界面`）——本次探针窗口**确实到达前台**（与 02:21 那次 `FOREGROUND_DENIED` 不同）。
- **截图/布局**：`pwin.getScreenshot()` 返回 1036×1325 正常画面（可见标题/按键条/面板；MENU 中心约 [612,465]）；LAYOUT key centers 客户端坐标记录正常。
- **窗口定向（模拟）点击**：`pwin.click([612,465])`（MENU 中心）返回 `{dispatched:true, foregroundChanged:null}`；等待后 `handle_key` 日志无 INPUT 记录、无画面状态变化。说明窗口定向模拟点击仍不达 Tk（与早前 C3 记录一致；即使前台已到）。
- **系统输入点击**：调用一次 `pwin.click([612,465], {useSystemInput:true})`；**等待 30s 超时（审批/交接未获应答；工具返回超时，未执行）**；日志仍无 INPUT 记录。按规则**未重试、未降级到自写 SendInput/脚本鼠标、未绕过审批**。探针 90s watchdog 于 06:53:11 自动 close，进程已退出（无残留窗口/Python）。
- **判定**：C3 真实系统鼠标输入本会话仍未验证；原有“宿主演示/输入未验”口径不变，不冒充通过；cua 系统输入审批请求可能已呈现给用户且未获批准（如有残留提示请以用户端为准）。后续：用户在场时批准系统输入/交接，或直接手动点击后用 `tools/real_input_probe.py` 日志核验；本会话不继续重试。

## 3. 收据与状态

- 3600s 产物 3 文件入库；m121/C3重试日志入库；m119/m112/入口§11/收口§13/验收/README/CHANGELOG/索引/进度同步。
- 测试计数保持 **684**（源 def 670；collect684）；无代码/测试改动（本报告与日志/soak 数据除外）。
- 收尾文档提交后 clean HEAD 运行 `doc_guard`（12 文件 0 命中）、`ci_local --layer docs`、`release_check --strict --portable-zip <当前 zip>` 复核通过（见入口 §11 收尾行）；**未发布/未上传/未签名/无 tag/无 remote**。
