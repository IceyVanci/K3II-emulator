# -*- coding: utf-8 -*-
"""R-9：追 0x40008120 这个坏 LR —— 它来自异常返回蹦床里的哪个全局？"""
import sys, os, struct, collections, bisect
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
def rd(a): return int.from_bytes(data[a-BASE:a-BASE+4], "little")
print("== 蹦床用到的字面量 ==")
for site, note in ((0x020B5150, "ldr sp,[pc,#0x58]"), (0x020B5180, "ldr r1,[pc,#0x28]")):
    lit = site + 8
    # 手工算：ARM 的 ldr 字面量 = 指令地址 + 8 + imm
    pass
lit1 = 0x020B5150 + 8 + 0x58
lit2 = 0x020B5180 + 8 + 0x28
print("   0x020B5150 ldr sp,[pc,#0x58] -> 池 0x%08X = 0x%08X" % (lit1, rd(lit1)))
print("   0x020B5180 ldr r1,[pc,#0x28] -> 池 0x%08X = 0x%08X" % (lit2, rd(lit2)))
print()
print("== 镜像里有没有 0x40008120 这个常量 ==")
pat = struct.pack("<I", 0x40008120)
offs, i = [], data.find(pat)
while i != -1:
    offs.append(BASE + i); i = data.find(pat, i + 1)
print("   %d 处: %s" % (len(offs), ["0x%08X" % a for a in offs[:10]]))
print()
print("== 镜像里 0x40008xxx 区间的常量（前 20 个不同值）==")
found = collections.Counter()
for off in range(0, len(data) - 4, 4):
    v = int.from_bytes(data[off:off+4], "little")
    if 0x40008000 <= v < 0x40009000:
        found[v] += 1
for v, n in sorted(found.items())[:20]:
    print("   0x%08X  %d 次" % (v, n))
print("   共 %d 个不同值" % len(found))
print()
print("== 那个蹦床函数完整反汇编 0x020B5120-0x020B51B8 ==")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
off = 0x020B5120 - BASE
for ins in md.disasm(data[off:off+0x98], 0x020B5120):
    print("   0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
