# -*- coding: utf-8 -*-
"""Focused upward tree, following only *executed* call sites (boot path)."""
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
CACHE={}
def groups(t):
    if t in CACHE: return CACHE[t]
    g={}
    for s,k,c in BR.get(t,[]):
        g.setdefault(start_of(s),[]).append((s,k,c))
    CACHE[t]=g; return g
OUT=[]
def say(s=""):
    OUT.append(s); print(s)
def tree(root,maxlvl,label,mode="exec"):
    say()
    say("="*76)
    say("== %08X %-30s %s" % (root,txt(root),label))
    say("="*76)
    seen={root}; frontier=[(root,1)]
    while frontier:
        nxt=[]
        for node,lvl in frontier:
            g=groups(node); total=sum(len(v) for v in g.values())
            pad="   "*(lvl-1)
            if total==0:
                say("%sL%d %08X %-26s <<< NO STATIC CALLER (input/indirect)" % (pad,lvl,node,txt(node)))
                continue
            say("%sL%d %08X %-26s %d fn / %d site(s)%s" % (pad,lvl,node,txt(node),len(g),total,
                "  [executed sites only]" if mode=="exec" else ""))
            for fs,rows in sorted(g.items(), key=lambda kv:(kv[0] is None,kv[0] or 0)):
                rows2=[r for r in rows if ex(r[0])] if mode=="exec" else rows
                if not rows2: continue
                say("%s   <- %-9s %-26s at %s" % (pad,("%08X"%fs) if fs else "UNRESOLVED",
                    txt(fs) if fs else "", ", ".join("%08X"%r[0] for r in rows2[:8])+(" ..." if len(rows2)>8 else "")))
                if fs and fs not in seen and lvl<maxlvl:
                    seen.add(fs); nxt.append((fs,lvl+1))
        frontier=nxt
        if not frontier:
            say("%s(end)"%("   "*(maxlvl-1)))

for t,lab in ((0x02703F98,"submit"),(0x02704028,"thunk -> 3F98"),(0x02704038,"release"),
              (0x02704044,"test/poll")):
    tree(t,4,lab,"exec")
open("_analysis/sa_poll_tree.txt","w",encoding="utf-8").write("\n".join(OUT))
print("\nwrote _analysis/sa_poll_tree.txt")
