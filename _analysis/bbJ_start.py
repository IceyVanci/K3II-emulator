
import sys, re, struct, collections
sys.path.insert(0,".")
from capstone import *
from k3ii.engine import snapshot as S
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
N=len(IMG)
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def img32(a):
    o=a-BASE
    if o<0 or o+4>N: return None
    return struct.unpack_from("<I",IMG,o)[0]
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def pnum(s):
    m=re.search(r"#(0x[0-9a-fA-F]+|\d+)",s)
    if not m: return None
    return int(m.group(1),16) if m.group(1).startswith("0x") else int(m.group(1))
def collect(entries):
    sites={}
    for g in entries:
        ins=list(md.disasm(bytes(IMG[g-BASE:g-BASE+0x600]),g))
        for k,i in enumerate(ins):
            if i.mnemonic not in ("bl","b"): continue
            t=pnum(i.op_str)
            if t is None: continue
            for j in range(k+1,min(k+4,len(ins))):
                j2=ins[j]
                if j2.mnemonic!="ldr": continue
                off=pnum(j2.op_str)
                if off in (8,0x0c,0x14):
                    sites[i.address]=(t,off); break
    return sites
sites=collect([0x022ED8FC,0x022ED77C,0x022ED754])
print("start sites: %d"%len(sites))
def getter_obj(G):
    ins=list(md.disasm(bytes(IMG[G-BASE:G-BASE+0x60]),G))
    lits=[]
    for i in ins:
        if i.mnemonic=="ldr" and "pc" in i.op_str:
            d=pnum(i.op_str)
            if d is not None: lits.append(i.address+8+d)
    for L in reversed(lits):
        v=img32(L)
        if v is not None and 0x40000000<=v<0x42000000 and u32(v) is not None:
            return v
    return None
rows=[]
for site in sorted(sites):
    t,off=sites[site]
    obj=getter_obj(t)
    vt=u32(obj) if obj else None
    meth=u32(vt+off) if vt else None
    rows.append((site,t,off,obj,vt,meth))
print("%-10s %-11s %-6s %-11s %-11s %s"%("site","getter","vtoff","obj","vtable","method"))
for r in rows:
    print("0x%08X 0x%08X  +0x%02X  0x%08X 0x%08X 0x%08X"%(r[0],r[1],r[2],r[3] or 0,r[4] or 0,r[5] or 0))
print("")
print("offset histogram:",dict(collections.Counter(r[2] for r in rows)))
print("num distinct getters:",len(set(r[1] for r in rows)))
