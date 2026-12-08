# -*- coding: utf-8 -*-
"""m15_windows_dis —— 通用反汇编小工具
   用法: python m15_windows_dis.py 0xLO [0xHI] [outfile.txt]
   自动标注 ldr/ldrb/ldrh Rx,[pc,#imm] 的字面量（ARM: PC = insn + 8），
   并标注 bl 目标。UTF-8 输出。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
from capstone.arm import *

IMG = open(r"_analysis/p0_image.bin", "rb").read()
BASE = 0x02000000
END = BASE + len(IMG)

def rd32(a):
    return struct.unpack_from("<I", IMG, a - BASE)[0] if BASE <= a <= END - 4 else None

lo = int(sys.argv[1], 16)
hi = int(sys.argv[2], 16) if len(sys.argv) > 2 else lo + 0x100
out = sys.argv[3] if len(sys.argv) > 3 else None

md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail = True
lines = ["=== 0x%08X .. 0x%08X ===" % (lo, hi)]
for i in md.disasm(bytes(IMG[lo - BASE:hi - BASE]), lo):
    note = ""
    if i.mnemonic.startswith("ldr") and len(i.operands) >= 2:
        m = i.operands[1]
        if m.type == ARM_OP_MEM and m.mem.base == ARM_REG_PC:
            lit = i.address + 8 + m.mem.disp
            v = rd32(lit)
            if v is not None:
                note = "   ; lit@0x%08X = 0x%08X" % (lit, v)
    lines.append("0x%08X  %-8s %-32s%s" % (i.address, i.mnemonic, i.op_str, note))
text = "\n".join(lines)
if out:
    open(out, "w", encoding="utf-8").write(text + "\n")
print(text)
