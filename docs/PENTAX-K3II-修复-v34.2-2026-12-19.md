# PENTAX K-3 II · v34.2 根因修复：--auto 的 uc-error 来自 matrix 采样破坏 R0–R12/LR（2026-12-19 23:xx）

> 接续 v34.1（`Session._run_worker` break + auto 停）追根因：**已闭环**。报告 `_analysis/m105_v34_2_tap_regs.md`；v34.1 见 [修复说明 v34.1](PENTAX-K3II-修复-v34.1-2026-12-19.md)。

## 修什么

- `KeyPad._invoke` 原来只还原 PC/SP/CPSR/timer/max_ins，没有还原 R0–R12/LR。`bridge.tap_matrix` 在 `--auto` 跑了 3 次 100k（ins≈1140500000）时直调 sample 后，调用者 R0/R1/R2/LR 被改写；下一次 auto run 从坏现场继续 → PC 0x40A01804、`UC_ERR_INSN_INVALID`。
- 修：`_CALL_SAVE_REGS = R0..R12 + LR`，`saved_regs = {r: uc.reg_read(r)}` 于 `_invoke` 开头保存，finally 中（还原 PC/CPSR/SP/timer 后）全部写回。
- 结果：3 runs→tap 4WD→4WOK→run 100k → **1140600156 max-instructions, last_run_error=None**；之后 10 次 run 全 max-instructions。v34.1 的 uc-error 兜底保留（防御），正常 auto 不再触发。

## 数字（v34.2，待全量 gate 填）

- collect **634**（+1）；源 def **620**；19 UI focused **142 passed**；+session **159 passed**；无字体 **154 passed, 5 skipped**；新回归 `test_sample_restores_continuation_registers_after_auto_runs` (17 regs before==after + next run OK)。
- 全量 gate（634）：**634 passed, 0 skipped, 1 warning in 397.38 s**（pytest 398.0 / verify_all 22.1 / verify_lv 11.6 / consistency 0.7）；四项 **432.4 s**；**AV 149**；wrapper **exit 0** elapsed 432.5s（23:39:22–23:45:55 本机）→ `_analysis/m105_gate_final_634.txt`；此前 v34.2 首轮 gate（GPR 修复后）634 passed/389.96s/四项423.8s/AV149 exit0（`m105_gate_full_634.txt`）；verify/selfcheck/demo：verify_evening **exit 0 / 全部通过**（9 段 16 项 OK，23:49:16）；selfcheck **exit 0 / 全部通过**（23:49:19）；run_demo --fast **exit 0**（23:49:32）→ `m105_verify_evening.txt` / `m105_selfcheck.txt` / `m105_demo_fast.txt`；clean-clone：HEAD `0cfc7f9`（v34.2）：zip **9,790,812 B**；tracked **4025**；初始 **4027=tracked4025+2**；collect **634**（1.64 s，exit0 2.1 s）；selfcheck OK（3.1 s）；focused **142 passed**（16.0 s）；`--fast` **33.4 s**（33.3 s；verify_all 21.3 / verify_lv 11.3 / consistency 0.7）；demo exit0（12.0 s）；clone `F:\gfx100s-emulator\_audit_cleanclone_v342_final` → `m105_clean_clone_v342_final.txt`。

## 边界

- 改 `k3ii/host/keypad.py` 宿主探针寄存器还原；不改 engine/Cpu/固件/镜像/检查点；只多保存 R0–R12/LR。
- reviewer-v30 v34.2 只读复核 **通过（无 Blocker/Major）**；其 1 个既有 Minor（pending IRQ/WFI/CPSR/stop_reason 现场被探针清空未还原）也已在收尾修：`saved_sched` 六字段开头保存、finally 还原；回归扩展 after_sched==before_sched（实测 `_pending_irq=29/_due_irq=29` 前后一致）。1 文档 Nit（`_invoke` 调用方措辞）已改。复核报告 `_analysis/m105_review_v34_2.md`。
- v34.0/34.1 MENU 与主窗固定尺寸不变。
