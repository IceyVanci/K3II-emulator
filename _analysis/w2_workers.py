# -*- coding: utf-8 -*-
"""W-2：45 个工人任务等的那些对象（0x40A03800 起，步长 0x28，类型 2）是谁建的？
把这一段的所有写按 PC 记下来，定位创建者。"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1
from k3ii.engine.cpu import Cpu
img = os.path.join(here, "p0_image.bin")
cpu = Cpu(open(img, "rb").read(), mode="strict", with_devices=True)
cpu.timer_enable = True
LO, HI = 0x40A03800, 0x40A04000
recs = []
bypc = collections.Counter()
def on_w(u, access, address, size, value, user):
    pc = u.reg_read(UC_ARM_REG_PC)
    bypc[pc] += 1
    if len(recs) < 300:
        recs.append((cpu.ins, cpu.timer_ticks, pc, address, value & 0xFFFFFFFF))
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=LO, end=HI)
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print("跑到 ins=%d ticks=%d  stop=%s" % (cpu.ins, cpu.timer_ticks, cpu._stop_reason))
print("该区间写 %d 次，涉及 %d 个 PC" % (sum(bypc.values()), len(bypc)))
print()
print("== 按 PC 排（前 15）==")
for pc, n in bypc.most_common(15):
    print("   pc=0x%08X  %d 次" % (pc, n))
print()
print("== 最早 40 条写 ==")
for ins, t, pc, a, v in recs[:40]:
    print("   ins=%-11d t=%-5d pc=0x%08X [0x%08X] = 0x%08X" % (ins, t, pc, a, v))
