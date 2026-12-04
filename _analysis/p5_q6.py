import json, re, struct
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
d=json.load(open("_analysis/p5_index.json")); lit=d["lit"]
vals={}
for s,r,v,t in lit: vals.setdefault(v,[]).append(s)
for v in (0x0000AA55,0x000055AA,0xAA55,0x55AA,0xEB,0x00000055):
    print("  literal 0x%08X : %s" % (v, ["%08X"%s for s in vals.get(v,[])][:6]))
print()
for kw in ("IO_PRO","IO_CHIPTOP",".bit.","BLOCK","REG.bit","IPCU","EXIU"):
    runs=[(BASE+m.start(), m.group().decode('latin1')) for m in re.finditer(rb"[\x20-\x7e]{4,}", img) if kw.encode() in m.group()]
    print("  %-10s runs=%d  e.g. %s" % (kw, len(runs), " | ".join("%08X:%s"%(a,s[:48]) for a,s in runs[:3])))
print()
# 0xAA55 as movw immediate
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True; md.skipdata=True
hits=[]
for start in range(BASE,BASE+len(img),0x20000):
    for i in md.disasm(img[start-BASE:start-BASE+0x20000],start):
        if i.id==0: continue
        if i.mnemonic in ("movw","mov","cmp","movt") and len(i.operands)==2 and i.operands[1].type==2 and (i.operands[1].imm&0xFFFF)==0xAA55:
            hits.append(i.address)
print("  imm 0xAA55 sites:", ["%08X"%a for a in hits[:10]], "count", len(hits))
