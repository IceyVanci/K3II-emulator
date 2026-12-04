# -*- coding: utf-8 -*-
"""R-7：C-Core 在 DRAM 里执行的那段（0x40409xxx）到底有没有内容？"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
cpu = Cpu(data, mode="strict", with_devices=True); cpu.timer_enable = True
# 统计 A9 对整个 0x40400000-0x404FFFFF 的写
seg = [0x40400000, 0x40500000]
writes = collections.Counter() if False else None
import collections
wcnt = collections.Counter()
def on_w(u, access, address, size, value, user):
    if seg[0] <= address < seg[1]:
        wcnt[(address >> 12) << 12] += 1
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print("A9 跑到 ins=%d ticks=%d" % (cpu.ins, cpu.timer_ticks))
print("A9 对 0x40400000-0x404FFFFF 的写：%d 次，涉及 %d 页" % (sum(wcnt.values()), len(wcnt)))
for p, n in wcnt.most_common(8):
    print("   页 0x%08X  %d 次" % (p, n))
print()
print("== 直接看 0x40409000 起 64 字节 ==")
try:
    b = bytes(cpu.mu.mem_read(0x40409500, 64))
    print("   " + b.hex())
    if b == b"\x00" * 64:
        print("   >>> 全 0：C-Core 在 DRAM 里执行的是零，不是 DSP 程序")
except Exception as e:
    print("   读不到: %s" % e)
print()
print("== 用 capstone 看 0x40409500 处（如果是零会全是 andeq）==")
try:
    b2 = bytes(cpu.mu.mem_read(0x404094F0, 0x40))
    n = 0
    for ins in md.disasm(b2, 0x404094F0):
        print("   0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str)); n += 1
        if n >= 10: break
except Exception as e:
    print("   %s" % e)
