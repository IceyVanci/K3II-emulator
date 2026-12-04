import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail=True
for a in (0x026EFC5C, 0x02000050):
    off=a-BASE
    for i in md.disasm(img[off:off+4], a):
        print(hex(i.address), i.mnemonic, i.op_str, "nops=",len(i.operands))
        for op in i.operands:
            print("   type=%d reg=%s imm=%s mem.base=%s disp=%s" % (op.type, op.reg if op.type==1 else "-", op.imm if op.type==2 else "-", op.mem.base if op.type==3 else "-", op.mem.disp if op.type==3 else "-"))
