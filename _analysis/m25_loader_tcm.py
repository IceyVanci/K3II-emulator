# -*- coding: utf-8 -*-
"""M25-5（辅助）：A9 复位路径 0x02000200-0x02000400 与 C 启动 0x02020220-0x020202A0 的
TCM 相关反汇编，回答"A9 自己有没有配置/使用 ITCM"。
"""
import sys, os
import struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.skipdata = True


def u32(a):
    return struct.unpack_from("<I", img, a - BASE)[0]


for lo, hi, tag in ((0x02000200, 0x02000250, "A9 复位入口 + MIDR 判定"),
                    (0x0200022C, 0x02000340, "A9 分支：TCM/FPU/MMU 初始化"),
                    (0x02020250, 0x020202A0, "C-Core C 启动：6 组栈 + TCM 配置")):
    print("=" * 78)
    print("%s  0x%08X-0x%08X" % (tag, lo, hi))
    print("=" * 78)
    for ins in md.disasm(img[lo - BASE: hi - BASE], lo):
        mark = ""
        if ins.mnemonic in ("mcr", "mrc"):
            mark = "   <<< CP15"
        print("  0x%08X  %08X  %-8s %s%s" % (ins.address, u32(ins.address), ins.mnemonic, ins.op_str, mark))
    print()

print("=" * 78)
print("A9 初始化路径的常量池 0x02000400-0x02000500（每个 (src,dst,len) 三元组的来源）")
print("=" * 78)
def region(a):
    if 0x00000000 <= a < 0x00010000: return "低ITCM"
    if 0x00100000 <= a < 0x00200000: return "ITCM"
    if 0x01000000 <= a < 0x01100000: return "代码SRAM"
    if BASE <= a < BASE + len(img): return "ROM"
    if 0x40000000 <= a < 0xC0000000: return "DRAM"
    if 0xC0000000 <= a < 0xC0010000: return "共享SRAM"
    return "?"
for a in range(0x02000400, 0x02000500, 16):
    ws = [u32(a + k) for k in (0, 4, 8, 12)]
    print("  0x%08X: %08X %08X %08X %08X   %s"
          % (a, ws[0], ws[1], ws[2], ws[3],
             " ".join("%-9s" % region(v) for v in ws if v)))
print()
print("A9 初始化里 6 组 (src,dst,len) 拷贝调用的实参（按 0x02000268-0x02000308 的 ldr 顺序解出）：")
LIT = {}
for a in range(0x0200022C, 0x02000340, 4):
    w = u32(a)
    if (w >> 28) == 0xF or (w & 0x0F7F0000) != 0x051F0000:
        continue
    imm = w & 0xFFF
    lit = a + 8 + imm if (w & 0x00800000) else a + 8 - imm
    if BASE <= lit < BASE + len(img):
        LIT[a] = (u32(lit), lit)
for a in sorted(LIT):
    v, lit = LIT[a]
    print("   ldr@0x%08X <- [0x%08X] = 0x%08X  (%s)" % (a, lit, v, region(v)))
