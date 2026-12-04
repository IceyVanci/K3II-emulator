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
print("=== vectors at 0x02000000 ===")
for a in range(0x02000000, 0x02000040, 4):
    print("  %08X = %08X" % (a, W(a)))
print()
print("=== 0x022F74F0 .. 0x022F7628 ===")
print(dis(0x022F74F0, 78))
