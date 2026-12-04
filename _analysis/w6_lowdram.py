# -*- coding: utf-8 -*-
"""W-6：A9 到底有没有往 0x40000000-0x40010000（第二核期望的代码/数据区）写过东西？"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from k3ii.engine.cpu import Cpu
img = os.path.join(here, "p0_image.bin")
cpu = Cpu(open(img, "rb").read(), mode="strict", with_devices=True)
cpu.timer_enable = True
LO, HI = 0x40000000, 0x40010000
bypage = collections.Counter()
first = {}
def on_w(u, access, address, size, value, user):
    p = (address >> 12) << 12
    bypage[p] += 1
    if p not in first: first[p] = (cpu.ins, cpu.timer_ticks, address, value & 0xFFFFFFFF)
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=LO, end=HI)
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print("A9 ins=%d ticks=%d  stop=%s" % (cpu.ins, cpu.timer_ticks, cpu._stop_reason))
print("0x40000000-0x4000FFFF 写 %d 次，涉及 %d 页" % (sum(bypage.values()), len(bypage)))
for p, n in sorted(bypage.items())[:16]:
    i, t, a, v = first[p]
    print("   页 0x%08X  %5d 次  首次 ins=%d t=%d @0x%08X=0x%08X" % (p, n, i, t, a, v))
print()
print("== 最终 0x40000000 / 0x40008000 / 0x40008120 / 0x40010DC4 的内容 ==")
for a in (0x40000000, 0x40001000, 0x40008000, 0x40008120, 0x40010DC4):
    try:
        v = int.from_bytes(bytes(cpu.mu.mem_read(a, 4)), "little")
        print("   0x%08X = 0x%08X" % (a, v))
    except Exception as e:
        print("   0x%08X 读不到: %s" % (a, e))
