
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG = open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for i in md.disasm(bytes(IMG[0x0282A8F0-BASE:0x0282A940-BASE]), 0x0282A8F0):
    print("  0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
print()
# 显示 0x0282A938 及邻近的 literal pool 内容（被 ldr rX,[pc,#imm] 引用）
for addr in (0x0282A938, 0x0282A93C):
    w = struct.unpack_from("<I", IMG, addr-BASE)[0]
    print("word@0x%08X = 0x%08X" % (addr, w))
