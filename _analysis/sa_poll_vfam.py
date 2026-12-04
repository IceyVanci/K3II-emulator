# -*- coding: utf-8 -*-
import struct, json
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE=0x02000000
img=open("_analysis/p0_image.bin","rb").read(); N=len(img)
BIT=open("_analysis/p5_bitmap.bin","rb").read()
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def ex(a):
    i=(a-BASE)>>2
    return bool(BIT[i>>3]&(1<<(i&7))) if 0<=i<len(BIT)*8 else False
def w32(a):
    o=a-BASE; return int.from_bytes(img[o:o+4],"little") if 0<=o<=N-4 else None
def first(a):
    w=w32(a)
    if w is None: return "?"
    for ins in md.disasm(struct.pack("<I",w),a): return "%s %s"%(ins.mnemonic,ins.op_str)
    return "?"
FN=[0x023001A0,0x02301D3C,0x02303D50,0x02308FC4,0x024BA808,0x02513A40,0x02518498,0x02519A04,
    0x0251F7C0,0x02524A90,0x02526A64,0x025551E4,0x0258C5BC,0x0258E9D0,0x02594978,0x025A1078,
    0x025A5AA4,0x026305B0,0x02662C04,0x026C07CC,0x026DB570,0x026E20B4,0x026EFEBC,0x026FEAEC,
    0x026FF700,0x0270DED0,0x02737DE4,0x0273EFB8,0x02742AB8,0x02787F18,0x02792528,0x027DA608,
    0x02814EA0,0x0281E6C0,0x02822090]
print("== slot-2 (vtable+8) registration of each thunk caller ==")
print("%-10s %-12s %-6s %-10s %s" % ("func","vtable","index","slot0","note"))
tabs={}
for f in FN:
    b=struct.pack("<I",f); hits=[]; k=img.find(b)
    while k>=0: hits.append(BASE+k); k=img.find(b,k+1)
    if not hits:
        print("%-10X %-12s %-6s %-10s %s" % (f,"-","-","-","no .word ref (direct-called only / unresolved)"))
        continue
    for h in hits:
        # walk back to start of the pointer run
        s=h
        while s-4>=BASE and BASE <= w32(s-4) < BASE+N and (w32(s-4)&1)==0:
            s-=4
        idx=(h-s)//4
        tabs.setdefault(s,[]).append((f,idx))
        print("%-10X %-12X %-6d %-10s %s" % (f,s,idx,("%08X"%w32(s)), first(w32(s))))
print()
print("== vtable dumps (16 entries) ==")
for t in sorted(tabs)[:6]:
    print()
    print("  vtable @%08X  (slot2 holders: %s)" % (t, ", ".join("%08X"%f for f,_ in tabs[t])))
    for k in range(0,16):
        a=t+4*k; w=w32(a)
        mark = ("-> %s" % first(w)) if (w is not None and BASE<=w<BASE+N) else ""
        print("     [%2d] %08X: %08X  %s" % (k,a,w,mark))
print()
print("== refs of 0x0271FFF0 / 0x02565CB0 / 0x02720034 context ==")
for t in (0x0271FFF0,0x02565CB0,0x025A573C):
    b=struct.pack("<I",t); hits=[]; k=img.find(b)
    while k>=0: hits.append(BASE+k); k=img.find(b,k+1)
    print("  %08X .word refs=%d %s" % (t,len(hits),", ".join("%08X"%h for h in hits[:8])))
