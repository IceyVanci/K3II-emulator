# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print("== 描述符源地址 0x020D2CE4 处的内容 ==")
off = 0x020D2CE4 - BASE
b = data[off:off+64]
print("   hex: " + b.hex())
n = 0
for ins in md.disasm(data[off:off+64], 0x020D2CE4):
    print("   0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str)); n += 1
    if n >= 12: break
if n == 0: print("   （反汇编不出指令：不是 ARM 代码）")
print()
print("== 同区域 0x020D2000-0x020D4000 看起来像什么 ==")
import collections
zero = 0; total = 0
for a in range(0x020D2000, 0x020D4000, 4):
    v = int.from_bytes(data[a-BASE:a-BASE+4], "little")
    total += 1
    if v == 0: zero += 1
print("   4 字节字 %d 个，其中 0 有 %d 个（%.0f%%）" % (total, zero, 100.0*zero/total))
print()
print("== 描述符里的另一个 DRAM 地址 0x400060F8 对应镜像里有没有对应块？==")
print("   （这只是确认描述符不是随手写的）")
for t in (0x020D2CE4, 0x020D2D00, 0x020D3000):
    print("   0x%08X -> %s" % (t, data[t-BASE:t-BASE+16].hex()))
