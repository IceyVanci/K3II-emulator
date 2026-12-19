> 后续：v34.2 已查明并修掉 uc-error 根因（KeyPad._invoke 未还原 R0–R12/LR）→ `m105_v34_2_tap_regs.md` / [修复 v34.2](docs/PENTAX-K3II-修复-v34.2-2026-12-19.md)；本文 §2.2/§4 的 v34.1 兜底保留。

# m104 · v34.1：用户实测反馈修复——窗口宽度自动抖动 + 进菜单后卡死

> 触发：v34.0 交付后用户关闭窗口回报「1.窗口宽度会自动不断变化 2.menu菜单进入后会卡死」。本报告记录复现、根因、修复与验证。
> 基线：`728b019`（v34.0 收口）→ 本轮修改 `app.py` / `session.py` / `run_ui.py` / `test_ui_realscreen.py` / `test_ui_session.py` + 文档。**没有改固件/镜像/检查点/Cpu 引擎**。

## 0. 结论（两条都不是菜单语义本身）

1. **窗口宽度自动抖动**：Tk 顶层窗口没设显式 geometry，根窗每次按子控件 reqwidth 自动定型。status 文本、caption 文本（进入 menu 后 `CAPTION_MENU` 更长）、help 上下文每次 capture/轮询变化 → 根窗宽度在 **794↔1036** 之间来回；自动整理（auto_arrange）又跟着主窗宽度重排三面板（10s 处观察到三面板集体从 x1083 跳到 x841）。菜单页 `CAPTION_MENU` 的 caption reqwidth=981 又引入 1001 宽，按钮位置随窗口宽度变化。
2. **进菜单后卡死**：`--auto` 每 1.5s 调 `session.run(100_000)` 推进模拟器。某次推进里 `Cpu.run()` 抛 `UC_ERR_INSN_INVALID`（Invalid instruction，PC 停在无效指令，`ins≈1140500173`）；`Session._run_worker` 的 while 循环看不到错误，继续 `advance()` 想补到 target —— 但每轮只在 code hook 里 +1 条，再立刻抛同样的错，于是从 5.91 一直逐条重试到窗口关闭（12.62），把 **k3ii-ui-worker 独占**。矩阵键 4WD/4WR/4WOK 的 tap_matrix/handle_key 全排在它后面，所以菜单看起来卡死（主线程直接处理的 KEY90/MENU 还能把层从子菜单退回 root，但子菜单内的方向/确认键完全没响应）。

## 1. 复现（修复前）

- CUA 0.5s 轮询 12s（`run_ui.py --realscreen --auto --float-monitor --body-window --controls-window`）：main=**794×1308↔1036×1308**（5.5s、11s 处又缩回 794）；t=10s 三面板由 x=1083 跳 x=841。
- 无头宽度探针（stub state + auto_refresh_ms=1500）：`root` 792→938→792…；status 文本 reqwidth 52→549→177 时；进入 menu 后 caption_label reqwidth 568→**981**，root→1001；help_label 一直 762。根因是 Tk 顶层自动求 requested size。
- 真实 Session 快速点击探针（进入根页后 4WD→4WOK 进子菜单，然后连续 4WD→4WR→4WOK→KEY90）：进入子菜单后 4WD/4WR/4WOK 的 `HANDLE_KEY` 完全不出现；worker 日志 `WORK run START t=5.91 n=100000` 直到 close（12.0s+）才 END。不点击、停在子菜单也同：run 5.90→12.62。
- 逐次 resume 日志（修复前）：`resume 1140500156->1140500173 (target 1140600156) stop='uc-error' err='Invalid instruction (UC_ERR_INSN_INVALID)'`，之后每次只 +1 条（`1140503911->1140503912`、`...913→914`…）→ 以 0.01s/条 补 10 万条 ≈ 16 分钟量级（实际到 close 才停）。
- 对照：点击间隔 1.5s 的慢序列当时能走完（4WD/4WOK/4WD/4WR 14M/4WOK/KEY90→status 14M），所以不是「菜单处理器写错」；是自动 run 的 uc-error 重试恰好在交互密集时吃掉 worker。

## 2. 修复

### 2.1 固定主窗初始尺寸（app.py / run_ui.py）
- `TkApp.__init__` 新增可选 `main_size=None`；给出时在 `_build+主题` 之后 `root.geometry("%dx%d")`；其它模式（`main_size=None`）完全照旧。
- `run_ui.py` realscreen `app_kwargs` → `"main_size": (1034, 1293)`：Tk 客户区。实测在 1034 宽下，所有页 help/caption 的 max reqheight=1293（status 1276；menu 子菜单 1293）；CUA 外框 **1036×1325**；status/help/caption 文本再变也不改窗口，键位不再移动。
- 效果：CUA 24 次 0.2s 轮询 main 全部 `293,108,1036×1325`（不再抖）；面板 float 1343,10 515×440 / body 1343,458 790×312 / controls 1343,778 587×658，无叠（相对本轮 WM 初始定位；主右缘 1329 vs 面板左 1343 gap14）。

### 2.2 停止 uc-error 逐条重试，并停 auto 提示（session.py / app.py）
- `EmulatorSession.__init__` 加 `last_run_error=None`；`run()` 开头清空。
- `_run_worker` 捕获 `advance()` 返回 dict：若 `result.get("error")` 或 `stop_reason == "uc-error"` → `last_run_error = ...` 并 **break**。不改变 `Cpu`、机器状态、正常无错误路径。
- `_auto_step.done`：若 `session.last_run_error` 非空 → `self._auto_ms=0` 停自动刷新，状态栏「自动刷新已停止：固件运行出错（…）；宿主界面/菜单仍可操作」（sticky 4s）。
- 修复后：无点击序列 AUTO run 5.91→5.92 立即返回（不再到 12.62）；快速点击序列全通：`after-4WR si=1 status='矩阵键 4WR…'` → `4WOK`→layer root → `KEY90`→page status → `STEPRESULTS status 14M`，`MAIN_RC 0`，全程 w=1034。自动 run 报错后矩阵键仍能采样并驱动宿主菜单（模式仍可用）；这是**宿主界面不卡死 + 自动刷新停**，并不声称固件/模拟器不再停在 invalid PC（那是引擎/固件另一条线，本次未改引擎）。

## 3. 测试与验证

- `tests/test_ui_session.py` +2：`_ErrorMachine`（第一次 resume 只 +1 条并返回 uc-error）→ `s.run(10**6)` 1 次 resume 即返回、不重试到 target、`last_run_error` 有 Invalid；成功 run 清空 last_run_error。
- `tests/test_ui_realscreen.py`：run_ui 接线断言加 `"main_size": (1034, 1293)`。
- 定向：`test_ui_session.py` + `test_ui_realscreen.py` `test_ui_realscreen_menu.py` `test_ui_hostmenu.py` `test_ui_hostparams.py` `test_ui_matrix_keys.py` **79 passed**；原 19 个 UI focused 文件 **141 passed**；连同 session 的文件共 **158 passed**；无字体同集 **153 passed, 5 skipped**。
- collect **633**（v34.0 631 +2）；源 def **619**（617+2）。
- 复现/修复探针：`_analysis/refs/v34_width_probe_fixed.py`（root 固定1036）、`v34_real_autoclick_probe.py` 后修版输出 `v34_real_autoclick_after_uce_fix.txt`、`v34_real_noclick_probe2.py` 后修版（WORK run 5.91→5.92）。
- 全量 gate（633）/verify/selfcheck/demo/clean-clone 见收口 v34.0 续节（填数后提交）。

## 4. 边界 / 未做

- 不改引擎/固件/镜像/检查点；`_run_worker` 仅对 uc-error 早退，不改变正常 run 或 stop-idle 等语义。
- 自动刷新遇 uc-error 会停止并提示；固件 invalid PC 的根因未查（非本 hotfix 范围）；宿主菜单/键盘/窗口仍可用（已测 4WD/4WR/4WOK）。
- `main_size` 仅 realscreen 传；其它模式（默认/`--camera`/`--fwmenu` 等）`main_size=None` 行为不变。窗口仍允许用户手动缩放；固定仅是初始尺寸。
- 4 窗 CUA 实拍为 2560×1440 本机；小屏/DPI 未穷举。main 1036×1325（相对 v34.0 的 1036×1308 多 17px = submenu help 高度）。
- 用户实测请以最新窗口为准；我们仍不用 CUA 系统模拟鼠标冒充真鼠标（本次验证用 CUA 只读截图 + Tk event_generate 绑定 + 真实 Session/worker 的定时探针）。
