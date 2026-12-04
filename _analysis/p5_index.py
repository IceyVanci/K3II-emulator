import struct, json, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, arm
img = open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; END=BASE+len(img)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail=True; md.skipdata=True
PC=arm.ARM_REG_PC
lit=[]; adr=[]; movwt=[]; pend={}
CH=0x20000
for start in range(BASE, END, CH):
    for i in md.disasm(img[start-BASE:start-BASE+CH], start):
        if i.id==0:   # skipdata pseudo insn
            continue
        m=i.mnemonic
        try: ops=i.operands
        except Exception: continue
        if m in ("ldr","ldrb","ldrh","ldrsh","ldrsb","ldrd") and len(ops)>=2 and ops[0].type==1 and ops[1].type==3 and ops[1].mem.base==PC:
            t=(i.address+8+ops[1].mem.disp)&0xFFFFFFFF
            if BASE<=t<END-3:
                lit.append([i.address, ops[0].reg, struct.unpack_from("<I",img,t-BASE)[0], t])
        elif m=="add" and len(ops)==3 and ops[0].type==1 and ops[1].type==1 and ops[1].reg==PC and ops[2].type==2:
            adr.append([i.address,(i.address+8+ops[2].imm)&0xFFFFFFFF])
        elif m=="sub" and len(ops)==3 and ops[0].type==1 and ops[1].type==1 and ops[1].reg==PC and ops[2].type==2:
            adr.append([i.address,(i.address+8-ops[2].imm)&0xFFFFFFFF])
        elif m in ("movw","movt") and len(ops)==2 and ops[1].type==2:
            r=ops[0].reg; imm=ops[1].imm&0xFFFF
            if m=="movw": pend[r]=(imm,i.address)
            elif r in pend:
                lo,a=pend.pop(r); movwt.append([i.address,r,(imm<<16)|lo])
json.dump({"lit":lit,"adr":adr,"movwt":movwt}, open("_analysis/p5_index.json","w"))
print("lit sites (all pc-relative ldr):", len(lit))
print("adr sites:", len(adr))
print("movw/movt pairs:", len(movwt))
