# -*- coding: utf-8 -*-
"""m23_core1_extra.py - 补几个窗口 + API 家族。输出 -> _analysis/m23_core1_extra.txt"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
raw = open(IMG, "rb").read(); N = len(raw)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.skipdata = True
lines = []
def W(s=""):
    lines.append(s)
def off(a): return a - BASE
def rd32(a):
    o = off(a); return None if not (0 <= o <= N-4) else int.from_bytes(raw[o:o+4], "little")
def dis(lo, hi, note="", mark=()):
    W("--- 0x%08X .. 0x%08X  %s" % (lo, hi, note))
    for i in md.disasm(raw[off(lo):off(hi)], lo):
        W("  0x%08X  %-8s %-8s %s%s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str,
                                        "   <<<<<" if i.address in mark else ""))
    W("")

W("# m23_core1_extra.txt  L1-b 补充窗口")
W("")
W("== 0x020DA070..0x020DA0F0：另一个写 0xC0001FF8=0xAAAA5555 的现场 ==")
dis(0x020DA070, 0x020DA0F0, "R1 记为 0x020DA080 str r1,[0xC0001FF8]",
    mark=(0x020DA080, 0x020DA084, 0x020DA0D4))
W("   池 0x020DA2F8..0x020DA30C:")
for a in range(0x020DA2F8, 0x020DA30C, 4):
    W("      0x%08X = 0x%08X" % (a, rd32(a)))
W("")
W("== 0x02008404..0x02008500：A9 早启动电源/时钟块（含 ISB/DSB）==")
dis(0x02008404, 0x02008500, "MPCore/power 邻域", mark=(0x0200840C, 0x02008450, 0x020084F0))
W("== 0x020084F0..0x020085A0：0xFFFFA040 位操作家族 ==")
dis(0x020084F0, 0x020085A0, "bit20/bit21 set/clear/status 四个入口",
    mark=(0x0200854C, 0x02008554, 0x02008564, 0x02008574, 0x02008584))
W("== 0x02122A58..0x02122B10：0x02122A08 同族 API（置位/清位/查询？）==")
dis(0x02122A58, 0x02122B10, "位图 API 家族")
W("== 0x02020250..0x020202B0：第二核路径的 TCM 寄存器设置 + 硬件自旋 ==")
dis(0x02020250, 0x020202B0, "第二核 p15 c9 c1 TCM + 0xFFFB0010 bit0 自旋",
    mark=(0x0202025C, 0x02020288, 0x020202A0))
W("== 0x02020FE0..0x02021010：第二核末段（16 KiB 拷贝 + 跳 0x020214FC）==")
dis(0x02020FE0, 0x02021010, "拷贝 0x020CC000 -> 0x40000000")
open(os.path.join(HERE, "m23_core1_extra.txt"), "w", encoding="utf-8").write("\n".join(lines)+"\n")
print("\n".join(lines))
