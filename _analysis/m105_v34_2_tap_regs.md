# m105 · v34.2：`--auto` 触发 uc-error 的根因修复——KeyPad._invoke 未还原 R0–R12/LR

> 触发：v34.1 已把 uc-error 的卡死循环修掉（Session._run_worker break + auto 停）。继续追根因：为什么 `--auto` 运行跑到 ~114.05B 条后，点击矩阵键（4WD/4WOK…）之后的下一拍 auto run 会 `UC_ERR_INSN_INVALID`。
> 基线：`1fa43b3`（v34.1 收尾）；本轮修改 `k3ii/host/keypad.py` + `tests/test_ui_matrix_keys.py`；**不改固件/镜像/检查点/引擎 Cpu**。

## 0. 结论（根因已闭环）

`KeyPad._invoke()`（直调采样/折叠探针）只保存并还原 PC/SP/CPSR/timer/max_ins，**没保存/还原 R0–R12 与 LR**。`bridge.tap_matrix` 的 sample 直调 `0x0209BFE8` 返回后，调用者的 R0/R1/R2/LR 已被改写；当固件正在任意执行点（`--auto` 跑了 3 次 100k 后，ins=1140500000）采样，下一次 `Cpu.run()` 从被破坏的 caller 现场继续 → PC=**0x40A01804**、LR=0x0209C004，`UC_ERR_INSN_INVALID`。

**修**：`_CALL_SAVE_REGS = (R0..R12, LR)`；`_invoke` 开头 `saved_regs = {r: uc.reg_read(r)}`，finally 在还原 PC 后逐个 `uc.reg_write`。其余 timer/max_ins/CPSR/SP/PC 的旧还原保持不变。

## 1. 复现（plain EmulatorSession，无 UI）

- `s.boot('checkpoint')` → ins=1140200000。
- 3×`s.run(100_000)` → 1140500000（`--auto` 约在 5.9s 时到）。
- `InputBridge.tap_matrix('4WD')`（或 4WOK/4WL/etc 任一矩阵键）后再 `s.run(100_000)`：
  - **修前**：ins=1140500095（1 个 tap）或 1140500173（2 个 tap），stop=`uc-error`，last=`Invalid instruction (UC_ERR_INSN_INVALID)`，PC=`0x40A01804`，LR=`0x0209C004`。
  - 2 runs 后 tap → run 正常；4 runs 后 tap → run 正常；**3 runs 后任何矩阵 tap → 下一 run uc-error**（采样时调用者现场对固件后续执行很关键）。
- 寄存器 diff（3 runs 后 tap 4WD）：R0 0x7EA3A770→0、R1 0x03000000→0x0F002000、R2 0→0x10、LR 0x02151A2C→0x0209C004；PC/SP/CPSR 未变（← 旧的还原只覆盖这些）。
- 所以 v34.1 的 uc-error 并不是「--auto 必然到某个固件点坏了」，而是 **宿主 tap_matrix 采样在 114.05B 的固件状态下污染了继续执行寄存器**；v34.1 的 break + auto 停是正确兜底，但根因是宿主探针。

## 2. 修复后的证据

- `v341_auto_taps_probe.py`（3 runs → tap 4WD → 4WOK → state×6 → run 100k）：修后输出 `after tap run 1140600156 stop max-instructions last None`（原来 uc-error）。
- `v342_auto_after_taps_loop.py`：继续 post 0..9 共十次 run → 1140800000 … 1141700000，全部 `max-instructions`、`last None`；auto 不再中断。
- 新回归用例 `test_sample_restores_continuation_registers_after_auto_runs`（`tests/test_ui_matrix_keys.py`）：3 次 resume 后 tap 4WD；断言 17 个寄存器（R0–R12/SP/LR/PC/CPSR）before==after，下一次 resume `error is None` 且 `max-instructions`。
- 定向测试：`test_keypad.py` + `test_keypad_matrix.py` + `test_key_reach.py` + `test_host_fwstate.py` + `test_ui_matrix_keys.py` + `test_ui_session.py` → **92 passed**。
- 计数：collect **634**（633+1）；源 def **620**（619+1）；19 UI focused 文件 **142 passed**（+1 from matrix keys）；+session **159 passed**；无字体同集 **154 passed, 5 skipped**。
- 复核后最终 gate（含 saved_sched）：**634 passed, 0 skipped, 1 warning in 397.38 s**（pytest 398.0 / verify_all 22.1 / verify_lv 11.6 / consistency 0.7）；四项 **432.4 s**；**AV 149**；wrapper **exit 0** elapsed 432.5s（23:39:22–23:45:55 本机）→ `_analysis/m105_gate_final_634.txt`；此前 v34.2 首轮 gate（GPR 修复后）634 passed/389.96s/四项423.8s/AV149 exit0（`m105_gate_full_634.txt`）。

## 3. 边界

- 改的是 `k3ii/host/keypad.py`（宿主按键/探针层，不是 Cpu/engine/固件/镜像）；`_invoke` 的调用方是 `_call`(sample) 与 `collapse`（直接）。
- reviewer-v30 v34.2 只读复核 **通过（无 Blocker/Major）**：发现 1 个既有 Minor（`_invoke` 期间清空 `_pending_irq/_wfi_resume` 等且未还原；在 `_pending_irq=29/_due_irq=29` 时 tap 会丢一拍 IRQ）与 1 文档 Nit（`_invoke` 唯一调用方措辞）。**已在同轮收尾修**：`saved_sched = {_pending_irq,_irq_due,_due_irq,_wfi_resume,_cpsr_pending,_stop_reason}` 开头保存、finally 还原；回归断言 after_sched==before_sched 且 `before_sched['_pending_irq'] is not None`；实测 tap 前后 6 字段完全一致。
- 原有 `timer_enable/irq_period/max_ins/CPSR/SP/PC` 还原不变；仅新增 R0–R12/LR 的保存/还原。
- v34.1 的 `_run_worker` uc-error break + `_auto_step` 停自动提示保留：即使以后别处出现 uc-error，也不会再卡 UI；本修复后正常 --auto 实测不再触发。
- 不涉及菜单语义/像素；v34.0/34.1 的 MENU 行为、主窗固定尺寸不变。
