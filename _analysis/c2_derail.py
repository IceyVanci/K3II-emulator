# -*- coding: utf-8 -*-
"""C-2：第二核继续跑，直到 PC 落进 DRAM（0x40000000+）——那就是跑飞的点。"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
WIN_LO, WIN_HI = 0xC0000000, 0xC0010000
REL, RELVAL = 0xC0001FFC, 0xA55A5AA5
cpu = Cpu(data, mode="strict", with_devices=True)
cpu.timer_enable = True
rel = {"at": None}
def on_w(u, a_, address, size, value, user):
    if address == REL and value == RELVAL and rel["at"] is None: rel["at"] = cpu.ins
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
core.uc.mem_write(WIN_LO, bytes(cpu.mu.mem_read(WIN_LO, WIN_HI - WIN_LO)))
ring = collections.deque(maxlen=260)
def on_c(u, address, size, user): ring.append(address)
core.uc.hook_add(UC_HOOK_CODE, on_c, begin=0x00000000, end=0xFFFFFFFF)
bad = None
for step in range(1, 1200):
    r = core.run(max_ins=2000, timeout_s=8.0)
    pc = r["pc"]
    if 0x40000000 <= pc < 0x40C00000:
        bad = (step, pc); break
    if r["reason"] != "count":
        print("  step=%d pc=0x%08X reason=%s guard=%s" % (step, pc, r["reason"], r["guard"])); break
    if step % 25 == 0:
        print("  step=%-5d pc=0x%08X svc=%s" % (step, pc, dict(list(r["svc"].items())[:4])), flush=True)
print()
print("跑飞点: %s   累计指令约 %d" % (bad, (bad[0] if bad else 0) * 2000))
print("最后 200 条 PC:")
prev = None
for pc in list(ring)[-200:]:
    mark = "" if prev is not None and pc == prev + 4 else "  <-"
    prev = pc
    print("   0x%08X%s" % (pc, mark))
