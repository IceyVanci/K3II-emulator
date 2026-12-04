import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, arm
img = open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail=True
# manual scan for MOVW (cond=1110, 0011 0000 imm4 Rd imm12) and MOVT (0011 0100)
cnt=0; samples=[]
mw=0; mt=0
for off in range(0, len(img)-3, 4):
    w=struct.unpack_from("<I", img, off)[0]
    if (w & 0x0FF00000) == 0x03000000: mw+=1
    if (w & 0x0FF00000) == 0x03400000: mt+=1
print("raw movw count:", mw, "movt count:", mt)
# find a movw address and disassemble it
a=None
for off in range(0, len(img)-3, 4):
    w=struct.unpack_from("<I", img, off)[0]
    if (w & 0x0FF00000) == 0x03000000:
        a=BASE+off; break
print("first movw at 0x%08X raw=%08X" % (a, struct.unpack_from("<I", img, a-BASE)[0]))
for i in md.disasm(img[a-BASE:a-BASE+16], a):
    print("  %08X %-8s %s  nops=%d" % (i.address,i.mnemonic,i.op_str,len(i.operands)))
    for op in i.operands: print("     type=%d imm=%s reg=%s" % (op.type, op.imm if op.type==2 else "-", op.reg if op.type==1 else "-"))
