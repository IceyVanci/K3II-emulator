# -*- coding: utf-8 -*-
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
for t in (0x02703B3C,0x02703B78,0x02703BA4,0x02703BD0,0x02703BEC,0x02703C04,0x02703C40,
          0x02703C6C,0x02703C98,0x02703CB4,0x02703CCC,0x02703D08,0x02703D14,0x02703D60,
          0x02703A34,0x02703F24,0x02703F30,0x02703F40,0x02703F70,0x02703F88,0x02703F84,
          0x02703F68,0x02704064,0x02704060):
    rows=BR.get(t,[])
    print("%08X %-22s sites=%-4d %s" % (t,txt(t),len(rows),
        ", ".join("%08X%s"%(s,"*" if ex(s) else "") for s,k,c in rows[:12])))
    for s,k,c in rows[:6]:
        print("        caller fn %s  site %08X %s cond=%X" % (start_of(s),s,k,c))
