# -*- coding: utf-8 -*-
"""W-7：第二核自己有没有往 0x40000000-0x40010000 写东西？"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = os.path.join(here, "p0_image.bin")
data = open(img, "rb").read()
WIN = (0xC0000000, 0xC0010000); DRAM = (0x40000000, 0x40C00000)
LO, HI = 0x40000000, 0x40010000
cpu = Cpu(data, mode="strict", with_devices=True); cpu.timer_enable = True
cpu._stop_reason = ""; cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1]-WIN[0])))
core.uc.mem_write(DRAM[0], bytes(cpu.mu.mem_read(DRAM[0], DRAM[1]-DRAM[0])))
bypage = collections.Counter(); first = {}
def on_w(u, access, address, size, value, user):
    p = (address >> 12) << 12
    bypage[p] += 1
    if p not in first: first[p] = (address, value & 0xFFFFFFFF)
core.uc.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=LO, end=HI)
reason = "count"
for step in range(1, 200):
    r = core.run(max_ins=20_000, timeout_s=10.0)
    if r["reason"] != "count":
        reason = r["reason"]; break
print("第二核跑了约 %d 条，停止原因=%s pc=0x%08X svc=%s" % (step*20000, reason, core.pc, dict(core.svc)))
print("对 0x40000000-0x4000FFFF 的写：%d 次，涉及 %d 页" % (sum(bypage.values()), len(bypage)))
for p, n in sorted(bypage.items())[:16]:
    a, v = first[p]
    print("   页 0x%08X  %5d 次  首次 @0x%08X=0x%08X" % (p, n, a, v))
if not bypage: print("   >>> 第二核也没写过这块")
