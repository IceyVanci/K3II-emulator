
# -*- coding: utf-8 -*-
"""A-2 第三段：IRQ 0xB0 被取走、进入 0x022F453C 之后，上层到底有没有反应？

判据（全部可重复）：
  1) 是否真的进了 0x0256B748（驱动本体，s-irq 实测的二层目标）；
  2) 任务状态有没有变化（TCB 表 0x409F8008，stride 0xF0，+0x3B）；
  3) 内核对象的事件位图有没有变化（对象表 0x40A01808，stride 0x20，+0x1C）；
  4) 外部可观测：与「不注入」的对照组逐项对比。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R4, UC_ARM_REG_CPSR
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin")
SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
TCB_TABLE, TCB_STRIDE, TCB_STATE = 0x409F8008, 0xF0, 0x3B
OBJ_TABLE, OBJ_STRIDE = 0x40A01808, 0x20

def snapshot_state(cpu):
    uc = cpu.mu
    tasks = {}
    for s in range(96):
        try:
            tasks[s] = int.from_bytes(bytes(uc.mem_read(TCB_TABLE + s*TCB_STRIDE + TCB_STATE, 1)), "little")
        except Exception:
            break
    objs = {}
    for h in range(1, 211):
        try:
            objs[h] = int.from_bytes(bytes(uc.mem_read(OBJ_TABLE + (h-1)*OBJ_STRIDE + 0x1C, 4)), "little")
        except Exception:
            break
    return tasks, objs

def run_case(irq=None, budget=300_000):
    cpu, _ = S.restore(open(IMG, "rb").read(), S.read(SNAP), mode="strict", with_devices=True)
    uc = cpu.mu
    cpu.irq_period = 0; cpu.timer_enable = False
    cpu._pending_irq = None; cpu._irq_due = False
    t0, o0 = snapshot_state(cpu)
    pc0 = uc.reg_read(UC_ARM_REG_PC)
    cpsr0 = uc.reg_read(UC_ARM_REG_CPSR)
    foot = []
    entered = {"stub": False, "body": False, "vcall": False}
    def hook(uc_, addr, size, user):
        if addr == 0x022F453C: entered["stub"] = True
        elif addr == 0x0256B748: entered["body"] = True
        elif addr == 0x026EC508: entered["vcall"] = True
        if len(foot) < 6000 and (not foot or foot[-1] != addr):
            foot.append(addr)
    uc.hook_add(UC_HOOK_CODE, hook)
    taken0 = cpu.irqs_taken
    if irq is not None:
        cpu.irqs_raised += 1
        cpu._ic_pending(irq)
    r = cpu.run(entry=pc0, max_ins=cpu.ins + budget)
    t1, o1 = snapshot_state(cpu)
    d_tasks = {k: (t0.get(k), v) for k, v in t1.items() if t0.get(k) != v}
    d_objs = {k: (o0.get(k), v) for k, v in o1.items() if o0.get(k) != v}
    return {"cpu": cpu, "uc": uc, "stop": r.get("stop_reason"), "ins": cpu.ins,
            "pc": uc.reg_read(UC_ARM_REG_PC), "cpsr_in": cpsr0, "taken": cpu.irqs_taken - taken0,
            "foot": foot, "entered": entered, "d_tasks": d_tasks, "d_objs": d_objs,
            "irqs_taken": cpu.irqs_taken}

print("=== 对照组：不注入 ===")
base = run_case(None)
print("  stop=%s 末 pc=0x%08X 取走=%d 任务变化=%d 对象变化=%d 足迹唯一PC=%d"
      % (base["stop"], base["pc"], base["taken"], len(base["d_tasks"]), len(base["d_objs"]), len(base["foot"])))
print("  C-Core 驱动二层入口命中: %s" % base["entered"])
print()
print("=== 实验组：注入 IRQ 0xB0 ===")
exp = run_case(0xB0)
print("  stop=%s 末 pc=0x%08X 取走=%d 任务变化=%d 对象变化=%d 足迹唯一PC=%d"
      % (exp["stop"], exp["pc"], exp["taken"], len(exp["d_tasks"]), len(exp["d_objs"]), len(exp["foot"])))
print("  进入点: 存根0x022F453C=%s 驱动本体0x0256B748=%s vtable调用点0x026EC508=%s"
      % (exp["entered"]["stub"], exp["entered"]["body"], exp["entered"]["vcall"]))
print()
print("=== 差异（实验 - 对照）===")
only_exp = [p for p in exp["foot"] if p not in set(base["foot"])]
print("  实验组多出来的唯一 PC 数: %d" % len(only_exp))
print("  前 40 个: %s" % " ".join("%08X" % p for p in only_exp[:40]))
print()
print("  任务状态变化:")
for k in sorted(exp["d_tasks"]):
    print("    TCB[%2d] %s -> %s %s" % (k, exp["d_tasks"][k][0], exp["d_tasks"][k][1],
          "" if exp["d_tasks"][k] == base["d_tasks"].get(k) else "  <== 只有注入才发生"))
print("  内核对象位图变化:")
for k in sorted(exp["d_objs"])[:20]:
    print("    句柄 %3d +0x1C %s -> %s" % (k, "0x%08X" % exp["d_objs"][k][0], "0x%08X" % exp["d_objs"][k][1]))
