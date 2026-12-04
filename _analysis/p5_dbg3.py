import struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n, width=0):
    off=start-BASE; out=[]
    for i in md.disasm(img[off:off+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
    return "\n".join(out)
print("=== around 0x025C053C (90 sites for 0xD0014000) ===")
print(dis(0x025C0500, 40))
print()
print("=== around 0x028209F4 (27 sites for 0x30070000) ===")
print(dis(0x028209E0, 30))
print()
print("=== around 0x025C09CC (0xD0014900) ===")
print(dis(0x025C09C0, 24))
