# m82 · v23.0 曝光模式 × E-Dial 默认表（宿主简化）

> 日期：2026-12-19 凌晨场；goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`。
> 来源：K-3 II 手册 A4 `[E-Dial Programming]`（印刷 p.78 / PDF p.80；`_analysis/refs/k-3-2.txt` txt 6667–6720；默认表 p.24 / txt 2142–2170）与拍摄模式表（印刷 p.38–39/PDF p.40–41；txt 3400–3540）。

## 1. 做了什么

`k3ii/ui/hostdials.py`：`MODE_DIAL_DEFAULTS`（8 个曝光模式 → 前/后目标）+ `HostDials.apply_mode_defaults(mode=None)`：

| 曝光模式 | 前拨轮（Q） | 后拨轮（R） | 说明 |
|---|---|---|---|
| P | shutter 快门速度 | aperture 光圈 | 程序自动（手册 P 默认：Q 快门 / R 光圈） |
| Sv | （未指派） | iso 感光度 | 灵敏度优先：后拨轮 ISO |
| Tv | shutter 快门速度 | （未指派） | 快门优先：前拨轮快门 |
| Av | （未指派） | aperture 光圈 | 光圈优先：后拨轮光圈 |
| TAv | shutter 快门速度 | aperture 光圈 | 快门&光圈优先 |
| M | shutter 快门速度 | aperture 光圈 | 手动 |
| B | （未指派） | aperture 光圈 | Bulb |
| X | （未指派） | aperture 光圈 | 闪光同步 |

- 16 项中 `exposure_mode` 的值顺序 = 上表 8 模式；`PARAM_SPECS['exposure_mode']['values']` 与 `MODE_DIAL_DEFAULTS` 键完全一致（测试断言）。
- **自动套用**：`RealStatusSource.adjust_host_param('exposure_mode', delta)` 一旦 changed → 自动 `host_dials.apply_mode_defaults()`；在窗口参数台点 `曝光模式 +/−` 即看到两只拨轮的『目标』和『读数』随之变为该模式默认（未指派的显示 `（未指派）` + `—`，turn no-op）。状态栏追加 `；拨轮目标已按本模式 E-Dial 默认表套用（宿主简化）`。
- **手动覆盖**：自动套用后仍可 `目标 ◀/▶` 手动改；下次切曝光模式会再次套用该模式默认（与 E-Dial Programming 的『每模式各自默认』一致）；`套用 E-Dial 模式默认（按当前曝光模式）` 按钮随时按当前模式重套（没变化时状态栏说『已是 … 模式的 E-Dial 默认』）。
- `拨轮目标复位` 按钮仍恢复静态默认 `前→快门速度，后→光圈`（等价 P 的默认），与『按当前模式套用』分开。
- 全部恢复 `恢复手册示例（全部 16 项）`：`host_params.reset()` 后调 `apply_mode_defaults('P')`，故曝光模式回 P 时拨轮目标也回 P 默认。
- 帮助 `REALSCREEN_KEY_LEGEND` 增一行：说明『曝光模式：拨轮目标按手册 A4 E-Dial Programming 默认表自动套用（宿主简化：P 前快门/后光圈；Sv 后 ISO；Tv 前快门；Av 后光圈；TAv/M 前后；B/X 后光圈；M 绿键未做），可再手动改』。

## 2. 测试

- `test_host_dials_mode_default_table_and_apply_mode_defaults`：表全等/8 模式与参数值一致；apply_mode_defaults 显式/None/未知退回/幂等；Tv 后未指派 no-op；Sv 前未指派后 ISO。
- `test_realstatus_exposure_mode_auto_applies_e_dial_defaults`：P→Sv→Tv→Av→M→B→X 逐步断言目标；`host_dial_targets` 进 info；手动改后 `apply_host_dial_mode_defaults`；末项 X +1 不重套；全恢复回 P 默认。
- `test_tkapp_e_dial_mode_defaults_button_and_param_sync_without_tk`：参数台改模式 → 两拨轮目标/读数同步；按钮幂等文案；手动改后重套；Av 模式后拨轮可转、前 no-op；全恢复回 P。
- 结果（复核修复后）：`tests/test_ui_hostdials.py` 共 **10 tests**；focused（realscreen 31 + hostparams 8 + hostdials 10）= **49 passed**；无字体 44 passed, 5 skipped；collect **554**（源 def 540）。
- 复核 M1/m1/m2 已修：`HostDials.turn` 目标为 exposure_mode 时 changed 后也 `apply_mode_defaults()`；`RealStatusSource.reset_host_param('exposure_mode')` 回 P 时套 P 默认；`reset_host_params()` 也在只有目标被改时返回 True 并复位。见 `m80_hostdials.md` 与 `m83_review_v23.md`。

## 3. 诚实边界（比手册少什么）

- 只实现 **Q/R 两列默认表**；手册的 **M 列（绿键）** 未做（M=绿键：Reset/ISO AUTO、Return to G Mode、Program Line 等值不模拟）——帮助与计划均明写『M 绿键未做』。
- 不模拟 Program Shift / Program Line / 曝光程序语义、光圈联动、快门可用范围；只是**拨轮目标**的默认表。
- 模式名 Sv/Tv/Av/TAv 等按 Pentax 常用缩写/手册描述（Sensitivity/Shutter/Aperture Priority 等）命名；D 是宿主菜单文字，不是固件模式状态。
- **不是固件 E-Dial Programming 设置**：不写 NVRAM/检查点/镜像；不是读机内模式/拨盘。
- 未做到『E-Dial 按下/绿键』假按键；轮心仍是宿主『重置所控参数』（与 m80 一致）。
