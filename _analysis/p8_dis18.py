import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    return "\n".join(out)
print("=== 0x024D5890 .. 0x024D5910  (== 0xF branch of caller1) ===")
print(dis(0x024D5890, 32))
print()
print("=== 0x0251C8C8 .. 0x0251C930  (== 0xF branch of caller3) ===")
print(dis(0x0251C8C8, 26))
print()
for v in (0x30010000, 0x30011000, 0x30010100, 0x30011100):
    pat = struct.pack("<I", v); i=-1; hs=[]
    while True:
        i = img.find(pat, i+1)
        if i<0: break
        hs.append(BASE+i)
    print("literal %08X : %d  %s" % (v, len(hs), ["0x%08X"%x for x in hs[:8]]))
