import sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
N = len(img)
def w32(a):
    o = a - BASE
    return int.from_bytes(img[o:o+4], "little") if 0 <= o <= N-4 else None
def dis(start, end, label=""):
    print("="*76); print("### %08X..%08X %s" % (start,end,label)); print("="*76)
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail = True
    for ins in md.disasm(img[start-BASE:end-BASE], start):
        raw = w32(ins.address); tag=""
        if (raw>>24) in (0xEB,0xEA,0xFA):
            d = raw & 0xFFFFFF
            if d & 0x800000: d -= 0x1000000
            tag = "  ; -> %08X" % ((ins.address+8+d*4)&0xFFFFFFFF)
        print("%08X: %08X  %-7s %s%s" % (ins.address, raw, ins.mnemonic, ins.op_str, tag))
dis(0x02703900, 0x02703F98, "below")
