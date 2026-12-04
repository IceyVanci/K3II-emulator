# -*- coding: utf-8 -*-
"""Upward tree from the executed vtable-slot-2 dispatchers."""
import json, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE=0x02000000
img=open("_analysis/p0_image.bin","rb").read(); N=len(img)
idx=json.load(open("_analysis/sa_poll_index.json")); PRO=set(idx["prologues"])
BIT=open("_analysis/p5_bitmap.bin","rb").read()
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def ex(a):
    i=(a-BASE)>>2
    return bool(BIT[i>>3]&(1<<(i&7))) if 0<=i<len(BIT)*8 else False
def w32(a):
    o=a-BASE; return int.from_bytes(img[o:o+4],"little") if 0<=o<=N-4 else None
def is_ret(w):
    return w in (0xE12FFF1E,0xE1A0F00E) or (w is not None and (w & 0x0FFF8000)==0x08BD8000)
def reaches(p,site):
    for ins in md.disasm(img[p-BASE:site-BASE+4], p):
        if ins.address==site: return True
        if ins.address>site: return False
        if is_ret(w32(ins.address)): return False
    return False
def start_of(site,maxback=0x2000):
    if site in PRO: return site
    a=site
    while a-4>=BASE and site-(a-4)<=maxback:
        a-=4
        if a in PRO and reaches(a,site): return a
    a=site
    while site-a<=0x200:
        if a-4>=BASE and is_ret(w32(a-4)) and reaches(a,site): return a
        if a-4<BASE: break
        a-=4
    return None
def txt(a):
    w=w32(a)
    if w is None: return "?"
    for ins in md.disasm(struct.pack("<I",w),a): return "%s %s"%(ins.mnemonic,ins.op_str)
    return "?"
BR={}
for s,t,k,c in idx["branches"]: BR.setdefault(t,[]).append((s,k,c))
def groups(t):
    g={}
    for s,k,c in BR.get(t,[]): g.setdefault(start_of(s),[]).append((s,k,c))
    return g
OUT=[]
def say(s=""):
    OUT.append(s); print(s)
SEEDS=[0x026E7F60,0x026E7F94,0x026E7FE0,0x0282C9F4,0x0282D7B0,0x0282DC6C,0x0283192C]
SEEDS=[s for s in SEEDS]
say("="*76); say("upward from executed slot-2 dispatchers (executed sites only)"); say("="*76)
seen=set(SEEDS); frontier=[(s,1) for s in SEEDS]
while frontier:
    nxt=[]
    for node,lvl in frontier:
        g=groups(node); total=sum(len(v) for v in g.values())
        pad="   "*(lvl-1)
        if total==0:
            say("%sL%d %08X %-26s <<< NO STATIC CALLER" % (pad,lvl,node,txt(node)))
            continue
        rowsall=[r for v in g.values() for r in v]
        rowsx=[r for r in rowsall if ex(r[0])]
        say("%sL%d %08X %-26s %d fn/%d sites (%d executed)" % (pad,lvl,node,txt(node),len(g),total,len(rowsx)))
        for fs,rows in sorted(g.items(), key=lambda kv:(kv[0] is None,kv[0] or 0)):
            r2=[r for r in rows if ex(r[0])]
            if not r2: continue
            say("%s   <- %-9s %-26s at %s" % (pad,("%08X"%fs) if fs else "UNRESOLVED", txt(fs) if fs else "",
                ", ".join("%08X"%r[0] for r in r2[:8])+(" ..." if len(r2)>8 else "")))
            if fs and fs not in seen and lvl<3:
                seen.add(fs); nxt.append((fs,lvl+1))
    frontier=nxt
say()
say("done")
open("_analysis/sa_poll_disp.txt","w",encoding="utf-8").write("\n".join(OUT))
