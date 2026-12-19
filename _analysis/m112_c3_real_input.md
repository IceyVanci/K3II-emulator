> **Post-RC 重试注记（m121）**：2026-12-20 06:51–06:53 一次重试；`activate` 后 Win32 实测探针到达前台；窗口定向模拟点击仍不达 Tk（无 INPUT）；`useSystemInput:true` 点击等待审批 30s 超时未执行；未重试/未绕过/未降级；C3 真实输入仍未验证。详见 `_analysis/m121_post_rc_final_soak_c3_retry.md` 与 `m121_c3_retry.log`。

# m112 · v35.0 Phase C3：真实系统输入 smoke（本会话负结果：Windows 前台拒绝，未绕过）

> 2026-12-20 02:21–02:23 本机；基线 `a36dc45`（此前 C2 提交 94b282e/收据）。性质：只读可见探针 + CUA 尝试；**不改固件/镜像/检查点/引擎/像素**；未运行任何自写 SendInput 脚本。

## 1. 目标

- 按 Phase C 计划做可重复真实输入 smoke：在**真实可见窗口**用系统鼠标点 MENU/4WD/4WOK 等，验证系统输入→Tk→`RealStatusSource.handle_key`→画面变化；作为 C2 隐藏/程序化测试的独立补充。

## 2. 方法

- 可见探针 `_analysis/refs/v35_c3_real_input_probe.py`（本地产物，ignored；仅用于本次尝试）：启动真实 `TkApp`（realscreen 布局：1034×1293、key_order=REALSCREEN_KEY_ORDER），在 `RealStatusSource.handle_key` 外包日志；`after(800)` dump 键中心/几何；90s watchdog；不自动触发任何按键。
- 通过 CUA 列出窗口、截屏、读取布局日志；尝试 ① 后台窗口 `win.click([x,y])`（先取 fresh screenshot）② `app.activate()` 后（激活失败，见 §3）。
- 窗口/布局实测：CUA bounds `(15,8,1036×1325)`（主窗），标题 `PENTAX K-3 II 固件模拟器 · 虚拟界面`；Tk geometry `1034x1293+8+8`；`winfo_rootx/rooty=(16,39)`（客户区）；key_canvas screen origin=(213,439)。由键中心 client 值换算 MENU 本地点击点 **`[606,465]`**（canvas (408,34) + key_canvas origin − CUA outer x/y）。

## 3. 结果（原样记录）

1. CUA 能力：`platform=windows`，`sessionLocked=false`，`systemInput=true`，`keyboard=['window']`；`listApps` 找到 Python，可见窗口 `isOnScreen=true`。
2. 首次 `win.click`（未先取 fresh screenshot）工具返回 `SCREENSHOT_REQUIRED`（未派发）；随后取 fresh 1036×1325 screenshot 再 `win.click([606,465])` 返回 **`{dispatched: true, foregroundChanged: null}`**。
3. 等待 900ms 后复查：`_analysis/refs/v35_c3_input.log` **没有任何 handle_key 记录**；截屏 SHA-256 与点击前**相同**（36d88e…47e32f），画面仍为 Status 页。→ 后台 window 消息 click 未产生 Tk canvas 输入效果（dispatched 仅派发证据，不是完成证据）。
4. 尝试把该可见窗口带到前台：`app.activate()` 返回 **`FOREGROUND_DENIED: Windows refused foreground access; ask the user to focus the target window`**。按工具规则：未把未成功的激活当成功、未用其他工具绕过前台拒绝、未重试不确定输入。
5. 更早对紧凑窗口 `win.scroll`（C2 验证时）返回 **`FOREGROUND_REQUIRED`**；同样未激活/未重试；C2 滚动改用映射隐藏 Tk 自动断言并如实说明。
6. 探针已终止并确认无残留 Python 进程；未留下可见窗口。

## 4. 结论与边界

- **真实 SendInput/UIA/CUA 系统点击在本次会话未验证**；本机 Windows 拒绝前台（用户不在/未聚焦目标），CUA 后台窗口消息不足以驱动 Tk canvas。不能写「真实输入 smoke 通过」。
- 未使用自写 ctypes `SendInput`/`pyautogui`/`uiautomation` 等绕过 CUA 前台拒绝；这是有意的规则边界，也是 C3 的明确待补项：**需要用户把目标窗口置于前台（或授予可用前台会话）后重跑同一探针**。
- 已验证的替代证据（不冒充真实输入）：① 既有 `_analysis/refs/v35_menu_click_smoke.py` / `v35_menu_event_smoke.py` 直调 `_on_key_click`/Tk event 的宿主路径（B 阶段）；② C2 映射隐藏 Tk 中 `screen.handle_key('KEY90')` 进菜单后滚动可达；③ C2 真实可见窗口的尺寸/标题/状态与截图（只读）。
- 真实输入不是 C4 打包/soak 的前置：C4 soak 只观测 `--auto` 自动帧、窗口 bounds、内存/CPU/句柄；菜单可操作未在本轮真实点击验证，m113 如实标注。
- 产物：`_analysis/m112_c3_input_probe.log`（布局+START；无输入）；探针/截图/原始 stdout 在 `_analysis/refs/`（ignored，不入库）。
