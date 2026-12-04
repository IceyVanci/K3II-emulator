
"""C-Core 入口 0x02020100 起反汇编，看它在做什么、为什么在 0x0202025C 停。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG = open("_analysis/p0_image.bin", "rb").read()
BASE = 0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4], "little")
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for entry, n, label in ((0x02020100, 12, "入口"), (0x02020220, 22, "第二段")):
    print("=== %s 0x%08X ===" % (label, entry))
    k = 0
    for i in md.disasm(bytes(IMG[entry-BASE:entry-BASE+n*4+16]), entry):
        lit = ""
        if "[pc," in i.op_str:
            try:
                dd = int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"), 16)
                va = i.address + 8 + (dd if dd < 0x800 else dd - 0x1000)
                lit = "   ; [0x%08X]=0x%08X" % (va, u32(va))
            except Exception: pass
        print("0x%08X  %-8s %s%s" % (i.address, i.mnemonic, i.op_str, lit)); k += 1
        if k >= n: break
    print("")
print("=== 0x02020250 起的原始字 ===")
for a in range(0x02020250, 0x02020280, 4):
    print("   0x%08X: 0x%08X" % (a, u32(a)))
