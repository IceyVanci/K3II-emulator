# PENTAX K-3 II · v34.2 根因修复：--auto 的 uc-error 来自 matrix 采样破坏 R0–R12/LR（2026-12-19 23:xx）

> 接续 v34.1（`Session._run_worker` break + auto 停）追根因：**已闭环**。报告 `_analysis/m105_v34_2_tap_regs.md`；v34.1 见 [修复说明 v34.1](PENTAX-K3II-修复-v34.1-2026-12-19.md)。

## 修什么

- `KeyPad._invoke` 原来只还原 PC/SP/CPSR/timer/max_ins，没有还原 R0–R12/LR。`bridge.tap_matrix` 在 `--auto` 跑了 3 次 100k（ins≈1140500000）时直调 sample 后，调用者 R0/R1/R2/LR 被改写；下一次 auto run 从坏现场继续 → PC 0x40A01804、`UC_ERR_INSN_INVALID`。
- 修：`_CALL_SAVE_REGS = R0..R12 + LR`，`saved_regs = {r: uc.reg_read(r)}` 于 `_invoke` 开头保存，finally 中（还原 PC/CPSR/SP/timer 后）全部写回。
- 结果：3 runs→tap 4WD→4WOK→run 100k → **1140600156 max-instructions, last_run_error=None**；之后 10 次 run 全 max-instructions。v34.1 的 uc-error 兜底保留（防御），正常 auto 不再触发。

## 数字（v34.2，待全量 gate 填）

- collect **634**（+1）；源 def **620**；19 UI focused **142 passed**；+session **159 passed**；无字体 **154 passed, 5 skipped**；新回归 `test_sample_restores_continuation_registers_after_auto_runs` (17 regs before==after + next run OK)。
- 全量 gate（634）：__V342GATE__；verify/selfcheck/demo：__V342VERIFY__；clean-clone：__V342CLEAN__。

## 边界

- 改 `k3ii/host/keypad.py` 宿主探针寄存器还原；不改 engine/Cpu/固件/镜像/检查点；只多保存 R0–R12/LR。
- v34.0/34.1 MENU 与主窗固定尺寸不变。
