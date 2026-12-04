# -*- coding: utf-8 -*-
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE=0x02000000
img=open("_analysis/p0_image.bin","rb").read(); N=len(img)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def w32(a):
    o=a-BASE; return int.from_bytes(img[o:o+4],"little") if 0<=o<=N-4 else None
def first(a):
    w=w32(a)
    if w is None: return "?"
    for ins in md.disasm(struct.pack("<I",w),a): return "%s %s"%(ins.mnemonic,ins.op_str)
    return "?"
FN="""023001A0 02301D3C 02303D50 02308FC4 024BA808 02513A40 02518498 02519A04 0251F7C0
02524A90 02526A64 025551E4 0258C5BC 0258E9D0 02594978 025A1078 025A5AA4 026305B0
02662C04 026C07CC 026D8EA4 026DB570 026DE0A0 026E20B4 026EFEBC 026FEAEC 026FF700
0270DED0 02737DE4 0273D1B4 0273EFB8 02742AB8 02787F18 02792528 027DA608 02814EA0
0281E6C0 02822090 0285CC4C 02860CBC""".split()
FN=[int(x,16) for x in FN]
print("n =", len(FN))
stats={2:0,3:0,0:0}
rows=[]
for f in FN:
    b=struct.pack("<I",f); hits=[]; k=img.find(b)
    while k>=0: hits.append(BASE+k); k=img.find(b,k+1)
    if not hits:
        stats[0]+=1; rows.append((f,None,None)); continue
    best=None
    for h in hits:
        s=h
        while s-4>=BASE and BASE <= w32(s-4) < BASE+N and (w32(s-4)&1)==0: s-=4
        idx=(h-s)//4
        if best is None or idx<best[1]: best=(s,idx)
    rows.append((f,best[0],best[1]))
    stats[best[1]]=stats.get(best[1],0)+1
for f,s,i in rows:
    print("  %08X  table=%-9s idx=%s" % (f, ("%08X"%s) if s else "-", i))
print()
print("index histogram:", {k:v for k,v in sorted(stats.items())})
