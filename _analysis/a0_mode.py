
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
def rd32(a):
    o = a - BASE
    return struct.unpack_from("<I", data, o)[0] if 0 <= o <= len(data)-4 else None
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(a, b, title):
    print("=== %s  %08X..%08X ===" % (title, a, b))
    p = a
    while p < b:
        got = False
        for i in md.disasm(data[p-BASE:p-BASE+4], p):
            extra = ""
            if "[pc," in i.op_str:
                try:
                    d = int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#").rstrip("]"), 16)
                    if d >= 0x800: d -= 0x1000
                    va = i.address + 8 + d
                    extra = "   ; [%08X]=%08X" % (va, rd32(va) or 0)
                except Exception: pass
            print("%08X  %-8s %s%s" % (i.address, i.mnemonic, i.op_str, extra)); got = True
        if not got: print("%08X  .word   0x%08X" % (p, rd32(p) or 0))
        p += 4
    print()
dis(0x0209C720, 0x0209C760, "0x0209C720 入口")
dis(0x0209C860, 0x0209C8A0, "mode 分派 0x0209C860")
dis(0x0209CC30, 0x0209CC68, "折叠收尾 0x0209CC30")
