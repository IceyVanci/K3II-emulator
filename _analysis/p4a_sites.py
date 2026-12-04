
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def u32(a): return struct.unpack_from("<I", img, a-BASE)[0]
def dis(start, n):
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-10s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    return "\n".join(out)
print("=== words 0x02000400..0x02000540 ===")
for a in range(0x02000400, 0x02000540, 4):
    v = u32(a)
    note = ""
    if 0x02000000 <= v < 0x03010000: note = "  <-- code xref"
    if 0x40000000 <= v < 0x41000000: note = "  <-- RAM"
    print("  [%08X] = %08X%s" % (a, v, note))
print()
print("=== dis 0x020003C0..0x02000480 ===")
print(dis(0x020003C0, 48))
print()
print("=== around 0x02120A80 ===")
print(dis(0x02120A80, 20))
print("=== around 0x02128300 ===")
print(dis(0x021282E0, 30))
print("=== around 0x0212BC60 ===")
print(dis(0x0212BC60, 16))
print("=== around 0x021209A0 ===")
print(dis(0x021209A0, 16))
