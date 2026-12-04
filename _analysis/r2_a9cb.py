# -*- coding: utf-8 -*-
"""R-2：A9 里那段引用 0xCB000000 / 0x30030000 的代码（0x022FEA74）到底有没有被执行？"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
WATCH = {0x022FEA74: "引用 CB000000/30030000 的函数",
         0x022FF3C4: "引 CB000000 点1", 0x022FF3D8: "引 CB000000 点2",
         0x022FF448: "引 CB000000 点3", 0x022FF044: "引 30030000 点1",
         0x022FF0E4: "引 30030000 点2", 0x022FF184: "引 30030000 点3",
         0x022FF224: "引 30030000 点4",
         0x020B51D8: "第二核使能三连", 0x020B5238: "写 FFFB0000", 0x020B525C: "清 FFFB000C",
         0x02029AF8: "引 CB000000/30030000 的另一段", 0x02029840: "引 30030000"}
cpu = Cpu(data, mode="strict", with_devices=True); cpu.timer_enable = True
hits = collections.Counter(); first = {}
def hook(u, address, size, user):
    n = WATCH.get(address)
    if not n: return
    hits[n] += 1
    if n not in first: first[n] = (cpu.ins, cpu.timer_ticks)
touches = collections.Counter()
def on_m(u, access, address, size, value, user):
    if 0xCB000000 <= address < 0xCC000000: touches["0xCB000000 段"] += 1
    elif 0xFFFB0000 <= address < 0xFFFB1000: touches["0xFFFB0000 段"] += 1
    elif 0x30030000 <= address < 0x30031000: touches["0x30030000 段"] += 1
cpu.mu.hook_add(UC_HOOK_CODE, hook, begin=0x02000000, end=0x03000000)
cpu.mu.hook_add(UC_HOOK_MEM_READ, on_m)
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_m)
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print("跑到 ins=%d ticks=%d stop=%s" % (cpu.ins, cpu.timer_ticks, cpu._stop_reason))
print()
for a, n in WATCH.items():
    f = first.get(n)
    print("  0x%08X %-32s %8d 次  %s" % (a, n, hits.get(n, 0),
          ("首次 ins=%d t=%d" % f) if f else ""))
print()
print("== A9 对这三个段的实际访问 ==")
for k, v in touches.items(): print("   %s  %d 次" % (k, v))
if not touches: print("   （A9 一次都没碰过）")
