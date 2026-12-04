import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, arm
img = open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail=True
md.skipdata = True
n=0; unk=0
for i in md.disasm(img[0:0x10000], BASE):
    n+=1
    if i.id==0: unk+=1
print("decoded in first 64KiB:", n, "undefined:", unk)
pend={}; pairs=[]
for i in md.disasm(img[0:0x40000], BASE):
    m=i.mnemonic; ops=i.operands
    if m in ("movw","movt") and len(ops)==2 and ops[1].type==2:
        r=ops[0].reg; imm=ops[1].imm&0xFFFF
        if m=="movw": pend[r]=(imm,i.address)
        elif r in pend:
            lo,a=pend.pop(r); pairs.append((i.address,(imm<<16)|lo))
print("movw/movt pairs in first 256KiB:", len(pairs))
for a,v in pairs[:8]: print("  0x%08X -> 0x%08X" % (a,v))
