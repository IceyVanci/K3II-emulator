import sys, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
N = len(img)

def w32(a):
    o = a - BASE
    if o < 0 or o + 4 > N: return None
    return int.from_bytes(img[o:o+4], "little")

def dis(start, end, label=""):
    print("="*78)
    print("### DISASM %08X .. %08X  %s" % (start, end, label))
    print("="*78)
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    md.detail = True
    code = img[start-BASE:end-BASE]
    for ins in md.disasm(code, start):
        raw = w32(ins.address)
        tag = ""
        if (raw >> 24) in (0xEB, 0xEA):
            d = raw & 0xFFFFFF
            if d & 0x800000: d -= 0x1000000
            tgt = (ins.address + 8 + d*4) & 0xFFFFFFFF
            tag = ("  ; -> %08X" % tgt)
        elif (raw >> 24) == 0xFA:
            d = raw & 0xFFFFFF
            if d & 0x800000: d -= 0x1000000
            tag = ("  ; blx -> %08X" % ((ins.address + 8 + d*4) & 0xFFFFFFFF))
        print("%08X: %08X  %-8s %s%s" % (ins.address, raw, ins.mnemonic, ins.op_str, tag))

dis(0x02703F00, 0x02704140, "core region")
