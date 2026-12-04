import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, arm
img = open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000; END=BASE+len(img)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail=True; md.skipdata=True
PC=arm.ARM_REG_PC
site=0x025C053C; sreg=1; val=0xD0014000
regs={sreg:val}
n=0
for i in md.disasm(img[site-BASE:site-BASE+0x40], site):
    if i.id==0:
        print("SKIPDATA", hex(i.address)); continue
    n+=1
    try: ops=i.operands
    except Exception as e:
        print("ops err", e); break
    print("%08X %-8s %-20s nops=%d regs=%s" % (i.address,i.mnemonic,i.op_str,len(ops),{k:hex(v) for k,v in regs.items()}))
    for j,op in enumerate(ops):
        print("     op%d type=%d reg=%s base=%s disp=%s" % (j,op.type, op.reg if op.type==1 else "-", op.mem.base if op.type==3 else "-", op.mem.disp if op.type==3 else "-"))
    try: rw,rr=i.regs_access()
    except Exception as e: rw,rr=[],[]; print("   ra err",e)
    print("   writes:", rw)
    if n>4: break
