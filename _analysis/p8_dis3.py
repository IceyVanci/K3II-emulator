import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail = True
def W(a): return struct.unpack_from("<I", img, a-BASE)[0]
def dis(start, n):
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    return "\n".join(out)
print("=== 0x026160B0 .. 0x02616200 ===")
print(dis(0x026160B0, 84))
print()
print("literals near 0x02616150:")
for a in range(0x02616100, 0x02616280, 4):
    w = W(a)
    if w and (0x02000000 <= w < 0x03000000 or 0x30000000 <= w < 0x31000000 or 0xD0000000 <= w < 0xE0000000 or 0xF0000000 <= w):
        print("  %08X = %08X" % (a, w))
