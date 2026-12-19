# m105 · v34.2 只读复核：`KeyPad._invoke` 未还原 R0–R12/LR（uc-error 根因）

> 复核时间：2026-12-19 23:29–23:38（Asia/Shanghai）。对象：HEAD `ef4355f`（v34.2），父 `1fa43b3`（v34.1）；只读；唯一写入本文件。
> 我做了：读 `git diff 1fa43b3 ef4355f`（仅 9 文件：`k3ii/host/keypad.py`、`tests/test_ui_matrix_keys.py`、README/m104/m105/修复 doc/收口/验收/推进）、读 `KeyPad._invoke`/`collapse`/`sample` 与 `k3ii/engine/cpu.py` 的 run/irq 状态、跑新回归用例 1 个（**passed，非 skip**）、`--collect-only` 复核 **634**（73 文件）、独立脚本观察 3 次 resume→tap 4WD 前后寄存器与 Cpu 非寄存器标志（未跑全量 gate，未重跑修前复现）。

## 0. 结论

- **v34.2 复核通过：无 Blocker、无 Major。** R0–R12/LR 还原集合与顺序正确、只影响探针且不碰 engine/固件/镜像/检查点；新增回归用例通过；文档与 diff 基本一致（除 1 处 caller 措辞 Nit）。
- **1 个既有残留 Minor（非 v34.2 引入、不阻塞）**：`_invoke` 仍会清掉 `cpu._pending_irq/_irq_due/_due_irq/_wfi_resume`、`cpu._cpsr_pending` 不在保存范围、`_stop_reason` 清空不还原。实测 3 次 auto run 后 tap 前 `_pending_irq=29/_due_irq=29`，tap 后变 `None/None`（丢失一条已锁存的 timer IRQ；下一 tick 会重发）。另 run1 后 `_cpsr_pending=1610613011` 非空，若当时 sample 会被探针首条 hook 消费后随 CPSR 还原丢失。属探针既有隔离缺口，不影响本次崩溃修复；建议后续按『保存→探测期间清空→finally 还原』加固。
- **1 个 Nit（文档）**：`_analysis/m105_v34_2_tap_regs.md` §3 写『`_invoke` 的唯一调用方是 `_call`（sample/collapse）』不准确——`sample` 经 `_call`（keypad.py:304/382），`collapse` 是**直接** `_invoke`（keypad.py:417）。改为『仅 `_call`(sample) 与 `collapse` 内部调用』即可。

## 1. ① 修复核对（通过）

- diff：`k3ii/host/keypad.py` 新增 `_CALL_SAVE_REGS=(R0..R12, LR)`（:49-59，14 个）；`_invoke` 在 `pc_here=...` 后、任何探针改写前 `saved_regs={r: uc.reg_read(r) for r in _CALL_SAVE_REGS}`（:334）；finally 在 `hook_del`、CPSR、SP、timer/max_ins、PC 还原之后逐个 `uc.reg_write`（:363-369）。
- 顺序正确：保存发生在 `cpu._pending_irq=None`/CPSR 改写/LR=RETURN/R4/R0-R3 之前；还原时先写回 `cpsr0`（与保存时同一模式，banked R8–R12/LR 不串 bank）再写 R0–R12/LR；`hook_del` 先执行，还原过程不触发 `_on_code`；`max_ins/timer_enable/irq_period/SP/PC/CPSR` 旧逻辑保留。`saved_regs` 覆盖旧实现漏掉的全部 GPR（含 `r4` 入参路径）。
- 影响面：`_invoke` 无类外调用者——`_call`（唯一 caller `sample`）与 `collapse` 都是 KeyPad 内部探针；`collapse` 原本同样会污染继续现场，本次一并受益。diff 未改 `k3ii/engine/cpu.py`/固件/镜像/检查点（只 keypad+test+docs/README）。
- 实测：`pytest tests/test_ui_matrix_keys.py::test_sample_restores_continuation_registers_after_auto_runs -q` → **1 passed**（非 skip；17 regs before==after + 下一 resume `error is None`, `max-instructions`）。我的独立脚本同样 3×resume→`tap_matrix('4WD')`：`down.press=0x10/up.release=0x10`，下一 resume `1140600078 max-instructions err=None`（tap 探针自身执行 78 条，属既有累计 ins 语义）。`--collect-only` 合计 **634**，与 m105/提交信息一致。

## 2. ② 漏保存的调用者可见状态 / 副作用（既有残留，非本提交引入）

- 独立观察（同 §1 环境，3 次 `cpu.resume(cpu.ins+100_000)` 后）：
  - run0: `_pending_irq=29, _irq_due=False, _due_irq=29, _cpsr_pending=None, timer_enable=True, irq_period=0`
  - run1: `_pending_irq=29, _cpsr_pending=1610613011 (0x60000013)`；run2: `_pending_irq=29, _cpsr_pending=None`
  - tap 前 `{pending_irq:29, due_irq:29}` → tap 后 `{pending_irq:None, due_irq:None, stop_reason:''}`；`timer_enable=True/max_ins=1140500000` 正常还原；下一 run 正常。
- 对应代码 `keypad.py:335-338`（清空四个 IRQ/WFI 标志）、`:349-350`（`_stop_reason=""`）；`_cpsr_pending`（`cpu.py:60,215-216,251`）从未在 `_invoke` 保存/清空/还原。它们**均在 v34.2 diff 之外**（旧代码已有）。
- 影响评估：探针执行期间清空是必要的（避免 `_on_code` 取走调用者的挂起中断 / 消费 pending CPSR 修正）；但结束后未恢复 → ① 已锁存、I 位屏蔽中的 timer IRQ 29 会被丢掉一次（下一 timer tick 条件满足时 `_on_code` 会再次 `_arm_irq`，故不是永久失效/不是本次崩溃）；② 若 run 边界正好留有 `_cpsr_pending`（如 run1 状态），探针首条指令的 hook 会把该语义写回应用到探针的 CPSR，随后 finally 又用 `cpsr0` 覆盖 → 调用者的待回写丢失；③ `_stop_reason` 不清不还原（下一 `run()` 本就会重置，基本无害）；④ `ins/tail_pc/journal_marks/irq 计数` 随探针执行前进（既有、m105 未声称零副作用）。
- 建议（可选、非本提交阻塞）：`_invoke` 开头把 `_pending_irq/_irq_due/_due_irq/_wfi_resume/_cpsr_pending/_stop_reason` 一并存入 `saved`，探针期间清空，finally 末尾恢复；并把这几项加入回归 before==after。这样『无副作用采样』才严格成立。

## 3. ③ 文档准确性

- `_analysis/m105_v34_2_tap_regs.md` / `docs/PENTAX-K3II-修复-v34.2-2026-12-19.md` 的根因（旧代码只还原 PC/SP/CPSR 等、缺 R0–R12/LR）、修法（`_CALL_SAVE_REGS` 保存/finally 写回）、边界（不打改 engine/固件/镜像/检查点；改宿主探针层）与 diff 一致；『不改 Cpu/固件』属实。修复 doc 里 `__V342GATE__/__V342VERIFY__/__V342CLEAN__` 与 m105 全量 gate 仍待填（lead 告知 634 gate 在跑），属收口中间态，不作 finding。
- Nit：如上 §0『唯一调用方 `_call`』不对（`collapse` 直调 `_invoke`）；建议修正措辞。m105 的『修前 3 runs 后任何矩阵 tap → 下一 run PC=0x40A01804/LR=0x0209C004』我未重跑修前版本复核（旧代码确实未保存 R0–R12/LR，逻辑自洽）。

## 4. ④ 结论与未核实项

- **v34.2 复核通过（无 Blocker / 无 Major；1 个既有残留 Minor + 1 个文档 Nit）。** 该提交仅新增 17 寄存器中缺失的 GPR/LR 还原（R0–R12+LR；连同既有 SP/PC/CPSR 共 17 个），解决 m105 所述 `--auto` 3 次 run 后 tap_matrix 污染继续现场导致下一次 run `UC_ERR_INSN_INVALID` 的根因；v34.1 的 break/auto 停兜底保留。
- 未独立复核：修前失败场景的原始 0x40A01804 复现、m105 的 10 次后续 run 长循环（我只验到 tap 后下一次 resume 正常）、92 定向与全量 gate 634（他人/日志）；未改任何产品/测试/文档（仅写本文件）。
