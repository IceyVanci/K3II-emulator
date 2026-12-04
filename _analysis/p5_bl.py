import json, collections
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000; END=BASE+len(img)
md=Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail=True; md.skipdata=True
bl=[]; bx=[]
CH=0x20000
for start in range(BASE,END,CH):
    for i in md.disasm(img[start-BASE:start-BASE+CH], start):
        if i.id==0: continue
        if i.mnemonic in ("bl","blx") and i.operands and i.operands[0].type==2:
            bl.append((i.address, i.operands[0].imm & 0xFFFFFFFF))
json.dump([[a,t] for a,t in bl], open("_analysis/p5_bl.json","w"))
print("bl sites:", len(bl), " distinct targets:", len(set(t for a,t in bl)))
inv=collections.defaultdict(list)
for a,t in bl: inv[t].append(a)
for q in (0x0256D9C0,0x0256D18C,0x0256D104,0x0256FB7C,0x0256FBD4,0x022EC460,0x022ECFD8):
    print("  bl->0x%08X : %d sites %s" % (q, len(inv.get(q,[])), ["%08X"%x for x in inv.get(q,[])[:8]]))
