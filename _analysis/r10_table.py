# -*- coding: utf-8 -*-
"""R-10：0x40008120 是镜像里的常量（唯一一处 0x02036B30）。它是谁的表？
        以及 A9 到底有没有往 0x40008000-0x40009000 写东西（= 有没有装 DSP 程序）。"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print("== 0x02036B00 附近（0x40008120 所在的表）==")
off = 0x02036B00 - BASE
for i in range(0, 0x60, 4):
    a = 0x02036B00 + i
    v = int.from_bytes(data[off+i:off+i+4], "little")
    tag = ""
    if 0x40000000 <= v < 0x40C00000: tag = "  <- DRAM 地址"
    elif 0x02000000 <= v < 0x03000000: tag = "  <- 镜像地址"
    print("   0x%08X = 0x%08X%s" % (a, v, tag))
print()
from unicorn import UC_HOOK_MEM_WRITE
from k3ii.engine.cpu import Cpu
cpu = Cpu(data, mode="strict", with_devices=True); cpu.timer_enable = True
w = collections.Counter()
def on_w(u, access, address, size, value, user):
    if 0x40008000 <= address < 0x40009000: w[address] += 1
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print("== A9 对 0x40008000-0x40008FFF 的写 ==")
print("   %d 次，%d 个不同地址" % (sum(w.values()), len(w)))
for a, n in sorted(w.items())[:10]:
    print("   0x%08X  %d 次" % (a, n))
if not w: print("   >>> A9 一次都没写过：这段 DSP 程序从来没被装进去")
print()
print("== 最终 0x40008110-0x40008140 的内容 ==")
try:
    b = bytes(cpu.mu.mem_read(0x40008110, 0x38))
    print("   " + b.hex())
except Exception as e:
    print("   %s" % e)
