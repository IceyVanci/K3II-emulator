# PENTAX K-3 II · v34.1 用户实测反馈修复：窗口宽度抖动 + 进菜单后卡死（2026-12-19 15:xx）

> 触发：v34.0 交付后用户回报「1.窗口宽度会自动不断变化 2.menu菜单进入后会卡死」。证据/根因/修复/验证详见 `_analysis/m104_v34_1_width_freeze.md`；v34.0 功能见 [入口 v34.0](PENTAX-K3II-当前入口-v34.0-2026-12-19.md) / [收口 v34.0](PENTAX-K3II-收口-v34.0-2026-12-19.md)。

## 修什么

1. **窗口宽度自动抖**：Tk 根窗没显式 geometry，跟着 status/caption/help 文案 reqwidth 在 794↔1036（菜单 caption 又带 1001）来回；auto_arrange 跟着三面板跳。→ realscreen 主窗 `main_size=(1034,1293)` 显式几何（CUA 外框 **1036×1325**）。CUA 24×0.2s 轮询全部同 bounds，不再抖；四窗无叠。
2. **进菜单后卡死**：`--auto` 的 `session.run(100000)` 撞上 `UC_ERR_INSN_INVALID` 后 `Session._run_worker` 逐条重试补 target，占住 UI worker 数分钟；4WD/4WR/4WOK 的 tap_matrix 全排队 → 菜单死。→ `_run_worker` 遇 `error`/`stop_reason=uc-error` 立即 break；`_auto_step` 检测 `last_run_error` 后停自动刷新并在状态栏提示；宿主菜单/按键继续可用。快速点击复测：4WD→4WR→14M→4WOK→MENU→status；无点击 auto run 5.91→5.92 立即返回。

## 数字

- collect **633**（631+2：`test_ui_session.py` +2）；源 def **619**；19 个 UI focused 文件 **141 passed**；加 session 共 **158 passed**；无字体同集 **153 passed, 5 skipped**。
- 全量 gate（633，15:27:08–15:33:41 本机）：**633 passed, 0 skipped, 1 warning in 361.16 s**（pytest 361.9 / verify_all 19.9 / verify_lv 10.8 / consistency 0.8）；四项 **393.4 s**；**AV 148**；wrapper **exit 0** elapsed 393.5s（15:27:08–15:33:41 本机）→ `_analysis/m104_gate_full_633.txt`；verify/selfcheck/demo/clean-clone：verify_evening **exit 0 / 全部通过**（9 段 16 项 OK，15:36:33）；selfcheck **exit 0 / 全部通过**（15:36:36）；run_demo --fast **exit 0**（15:36:47）→ `m104_verify_evening.txt` / `m104_selfcheck.txt` / `m104_demo_fast.txt` / HEAD `4cde4bd`（v34.1）：zip **9,776,880 B**；tracked **4021**；初始 **4023=tracked4021+2**；collect **633**（1.80 s，exit0 2.3 s）；selfcheck OK（3.0 s）；focused **141 passed**（13.4 s）；`--fast` **31.1 s**（31.0 s；verify_all 19.6 / verify_lv 10.6 / consistency 0.8）；demo exit0（11.1 s）；clone `F:\gfx100s-emulator\_audit_cleanclone_v341_final` → `m104_clean_clone_v341_final.txt`。

## 边界

- 不改引擎/固件/镜像/检查点；`Session._run_worker` 只在 uc-error 时提前返回，正常路径不变。invalid PC 的根因不属本次 hotfix；auto 会停下并提示，宿主菜单/按键仍可操作。
- 仅 realscreen 传 `main_size`；其它模式不变；窗口仍可手动缩放。
