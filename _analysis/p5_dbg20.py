import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dw(lo,n):
    for k in range(0,n,16):
        a=lo+k
        print("  %08X  %s" % (a," ".join("%08X"%struct.unpack_from("<I",img,a-BASE+j)[0] for j in range(0,16,4))))
def dis(start,n):
    return "\n".join("  %08X  %-8s %-8s %s" % (i.address,i.bytes.hex(),i.mnemonic,i.op_str) for i in md.disasm(img[start-BASE:start-BASE+n*4], start))
print("=== words 0x020BC800..0x020BC900 ===")
dw(0x020BC800,0x100)
print()
print("=== disasm 0x020BC7C0..0x020BC840 ===")
print(dis(0x020BC7C0, 32))
