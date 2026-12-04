# -*- coding: utf-8 -*-
"""A-1a 第 11 步（动态）：IRQ 路径真实足迹 + 中断号。

**已被 a1a_trace2.py 取代，不要用这个的结论。**
失败原因：恢复后 c.ins 已经是 1.14e9，而我传的 max_ins 是相对小值（3000/250000），
cpu.run() 里 `self.ins >= self.max_ins` 立刻成立，于是每次续跑只前进 0~1 条指令，
输出看起来像「注入没成功」。正确做法是传绝对上限（c.ins + N），见 a1a_trace2.py。

注入走模拟器自己的「电平挂起」通路（cpu._ic_pending），
和 cpu.run() 里定时器 tick 走的是同一条路，不是绕过固件。
"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import collections
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_PC
from k3ii.engine import snapshot as S

IMG = open("_analysis/p0_image.bin", "rb").read()
c, _ = S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc = c.mu

# IRQ 路径的地址区间（静态确认过的那几段）
RANGES = [(0x02000018, 0x020000A0), (0x022EC29C, 0x022EC310),
          (0x02151BAC, 0x02151E00), (0x02127F00, 0x02128000),
          (0x025CD64C, 0x025CD6A0), (0x026EC490, 0x026EC520),
          (0x022F3200, 0x022F4C00)]


def in_irqpath(pc):
    for lo, hi in RANGES:
        if lo <= pc < hi:
            return True
    return False


state = {"rec": None, "cap": 4000, "counts": None}


def on_code(uc_, addr, size, user):
    if c._probing:
        return
    if state["rec"] is not None:
        if in_irqpath(addr) or addr == state.get("handler"):
            if len(state["rec"]) < state["cap"]:
                if not state["rec"] or state["rec"][-1][1] != addr:
                    state["rec"].append((c.ins, addr))
    if state["counts"] is not None and in_irqpath(addr):
        state["counts"][addr] += 1


uc.hook_add(UC_HOOK_CODE, on_code)


def inject(n):
    """走固件认的电平通路：把中断号写进 0xF810010C，等 I 位空窗口。"""
    c.irqs_raised += 1
    c._ic_pending(n)


def show_footprint(label, n, max_ins):
    state["rec"] = []
    state["handler"] = None
    pending = c.mu.reg_read(UC_ARM_REG_CPSR) & 0x80
    inject(n)
    r = c.resume(max_ins=max_ins)
    rec = state["rec"]
    state["rec"] = None
    print("=== %s：注入 IRQ %d (0x%X) ===" % (label, n, n))
    print("  注入前 CPSR.I=%d ; 执行 %d 条后 PC=0x%08X 停因=%s"
          % (1 if pending else 0, r["instructions"], c.mu.reg_read(UC_ARM_REG_PC), r["stop_reason"]))
    print("  IRQ 路径足迹 %d 条（去连续重复）:" % len(rec))
    for ins, pc in rec[:220]:
        print("    ins=%-9d 0x%08X" % (ins, pc))
    if len(rec) > 220:
        print("    ... 省略 %d 条" % (len(rec) - 220))
    print()
    return rec


print("复位点: pc=0x%08X cpsr=0x%08X ins=%d" % (c.mu.reg_read(UC_ARM_REG_PC),
                                                c.mu.reg_read(UC_ARM_REG_CPSR), c.ins))
print()
r29 = show_footprint("A. 真实定时器号 29", 29, 3000)
rB0 = show_footprint("B. 目标号 0xB0", 0xB0, 3000)

print("=== C. 连跑 300 万条，每 25 万条丢一次 tick(29)，统计真实中断足迹 ===")
state["counts"] = collections.Counter()
c.ins = 0
taken = 0
for k in range(12):
    c.irqs_raised += 1
    c._ic_pending(29)
    rr = c.resume(max_ins=250000)
    taken = c.irqs_taken
    print("  批次 %2d: ins=%d pc=0x%08X stop=%s irqs_taken=%d"
          % (k, c.ins, c.mu.reg_read(UC_ARM_REG_PC), rr["stop_reason"], taken))
    if rr["stop_reason"] == "idle-wfi":
        break
print("  实际取走的中断次数 irqs_taken = %d" % taken)
print("  IRQ 路径 PC 命中（按次数）:")
for pc, n in state["counts"].most_common(40):
    print("    0x%08X  %d 次" % (pc, n))
state["counts"] = None
