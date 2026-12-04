
"""dk9: 在 CSwitchTestMode 区找 adr/pc 相对引用，定位开关名串如何被引用。"""
import sys, os, struct, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
def rd32(a):
    o = a - BASE
    return struct.unpack_from("<I", data, o)[0] if 0 <= o <= len(data)-4 else None

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
START, END = 0x0285E400, 0x0285F0A0
print("=== 0x%08X..0x%08X 线性反汇编（含 pool）===" % (START, END))
addr = START
out = 0
while addr < END:
    got = False
    for ins in md.disasm(data[addr-BASE:addr-BASE+4], addr):
        print("%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
        got = True
        out += 1
    if not got:
        print("%08X  .word    0x%08X" % (addr, rd32(addr) or 0))
    addr += 4
    if out > 700: 
        print("... truncated")
        break
