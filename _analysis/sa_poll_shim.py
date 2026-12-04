# -*- coding: utf-8 -*-
import struct, json
BASE=0x02000000
img=open("_analysis/p0_image.bin","rb").read(); N=len(img)
idx=json.load(open("_analysis/sa_poll_index.json"))
BR={}
for s,t,k,c in idx["branches"]: BR.setdefault(t,[]).append((s,k,c))
BIT=open("_analysis/p5_bitmap.bin","rb").read()
def ex(a):
    i=(a-BASE)>>2
    return bool(BIT[i>>3]&(1<<(i&7))) if 0<=i<len(BIT)*8 else False
def w32(a):
    o=a-BASE; return int.from_bytes(img[o:o+4],"little") if 0<=o<=N-4 else None
def first(a):
    w=w32(a)
    if w is None: return "?"
    import capstone
    md=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_ARM)
    for ins in md.disasm(struct.pack("<I",w),a): return "%s %s"%(ins.mnemonic,ins.op_str)
    return "?"
for t in (0x022F5820,0x022ED020,0x022ED050,0x022ED390,0x022F57C4,0x026E8068,0x02565CB0,0x0271FFF0):
    b=struct.pack("<I",t); hits=[]; k=img.find(b)
    while k>=0: hits.append(BASE+k); k=img.find(b,k+1)
    print("%08X  bl/b sites=%d exec=%d | .word refs=%d %s" % (t,len(BR.get(t,[])),
        sum(1 for s,k,c in BR.get(t,[]) if ex(s)), len(hits), ["%08X"%h for h in hits[:6]]))
print()
print("== pointer run around 0x022F5820 (is it in a table?) ==")
# scan neighbourhood for runs of code ptrs covering 0x022F5820
def run_of(target):
    s=target
    while s-4>=BASE:
        w=w32(s-4)
        if w is not None and BASE<=w<BASE+N and (w&1)==0: s-=4
        else: break
    e=target
    while True:
        w=w32(e)
        if w is not None and BASE<=w<BASE+N and (w&1)==0: e+=4
        else: break
    return s,e
for t in (0x022F5820,0x022ED020):
    s,e=run_of(t)
    print("  %08X run %08X..%08X  (%d words) idx=%d" % (t,s,e,(e-s)//4,(t-s)//4))
    for k in range(-2, min(10,(e-s)//4+2)):
        a=s+4*k
        if a<BASE: continue
        w=w32(a)
        print("     [%2d] %08X: %08X  %s" % (k,a,w,first(w) if (w and BASE<=w<BASE+N) else ""))
