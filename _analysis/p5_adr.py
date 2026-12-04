import struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, arm
img = open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; END=BASE+len(img)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail=True
PC=arm.ARM_REG_PC
adr=[]; movwt=[]
pend={}
def is_code_like(v): return 0x02000000 <= v < 0x0300F000
CH=0x10000
for start in range(BASE, END, CH):
    for i in md.disasm(img[start-BASE:start-BASE+CH], start):
        m=i.mnemonic; ops=i.operands
        if m=="add" and len(ops)==3 and ops[0].type==1 and ops[1].type==1 and ops[1].reg==PC and ops[2].type==2:
            t=(i.address+8+ops[2].imm)&0xFFFFFFFF
            adr.append((i.address,t))
        elif m=="sub" and len(ops)==3 and ops[0].type==1 and ops[1].type==1 and ops[1].reg==PC and ops[2].type==2:
            t=(i.address+8-ops[2].imm)&0xFFFFFFFF
            adr.append((i.address,t))
        elif m in ("movw","movt") and len(ops)==2 and ops[1].type==2:
            r=ops[0].reg; imm=ops[1].imm&0xFFFF
            if m=="movw": pend[r]=(imm,i.address)
            elif r in pend:
                lo,a=pend.pop(r); movwt.append((i.address,(imm<<16)|lo))
print("ADR sites:", len(adr))
print("MOVW/MOVT pairs:", len(movwt))
tgt=["0x0275AC64","0x0272F248","0x027314CC","0x0271F328","0x0271F398","0x027A7996"]
for t in tgt:
    v=int(t,16)
    a1=[a for a,x in adr if x==v]
    a2=[a for a,x in movwt if x==v]
    print("  %s  ADR:%s  MOVWT:%s" % (t, ["%08X"%a for a in a1], ["%08X"%a for a in a2]))
# Also: which values does movwt produce in the 0x027xxxxx string area, count
import collections
c=collections.Counter()
for a,x in movwt:
    if is_code_like(x): c[x]+=1
print("\nmovwt producing in-image addresses: %d distinct %d" % (sum(c.values()), len(c)))
for x,n in c.most_common(10): print("   0x%08X x%d" % (x,n))
