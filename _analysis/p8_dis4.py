import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def W(a): return struct.unpack_from("<I", img, a-BASE)[0]
def dis(start, n):
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    return "\n".join(out)
print("=== 0x02753BF0 .. 0x02753D30 ===")
print(dis(0x02753BF0, 80))
print()
print("=== words 0x02753D30 .. 0x02753D80 (literal pool?) ===")
for a in range(0x02753D30, 0x02753D90, 4):
    print("  %08X = %08X" % (a, W(a)))
