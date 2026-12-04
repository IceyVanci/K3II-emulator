import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    return "\n".join("  %08X  %-8s %-8s %s" % (i.address,i.bytes.hex(),i.mnemonic,i.op_str) for i in md.disasm(img[start-BASE:start-BASE+n*4], start))
print("=== 0x0256FB40..0x0256FC10 ===")
print(dis(0x0256FB40, 52))
print()
def w(a): return struct.unpack_from("<I", img, a-BASE)[0]
print("pool 0x0256FC00..0x0256FC40:", " ".join("%08X"%w(a) for a in range(0x0256FC00,0x0256FC40,4)))
