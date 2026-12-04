
import sys, struct
sys.path.insert(0,".")
from capstone import *
from capstone.arm import *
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
    return struct.unpack_from("<I",IMG,o)[0]
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
def dis(start,nb,maxn=400):
    code=bytes(IMG[start-BASE:start-BASE+nb])
    out=[]
    for i in md.disasm(code,start):
        out.append(i)
        if len(out)>=maxn: break
        if i.mnemonic in ("pop",) and "pc" in i.op_str: break
        if i.mnemonic=="bx" and "lr" in i.op_str: break
        if i.mnemonic=="b" and i.op_str.startswith("#0x"): break
    return out
def collect(group_entry, off_expected):
    """disassemble a group function, return list of (getter, vtoff, site)"""
    res=[]
    ins=dis(group_entry,0x400)
    for k,i in enumerate(ins):
        if i.mnemonic=="bl" or i.mnemonic=="b":
            try: t=int(i.op_str[1:],16)
            except Exception: continue
            # look ahead for ldr rX,[rY,#off]
            for j in range(k+1,min(k+4,len(ins))):
                if ins[j].mnemonic=="ldr" and "#" in ins[j].op_str:
                    try: off=int(ins[j].op_str.split("#")[1],16)
                    except Exception: off=-1
                    if off in (8,0x0c,0x14):
                        res.append((t,off,i.address))
                        break
    return res
GROUPS=[("startA",0x022ED8FC),("startB",0x022ED77C),("startC",0x022ED754),("initA",0x022ED66C)]
allsites=[]
for name,g in GROUPS:
    r=collect(g,None)
    print("=== %s @0x%08X : %d getter call sites"%(name,g,len(r)))
    for t,off,site in r:
        print("    site 0x%08X  getter 0x%08X  vtoff +0x%02X"%(site,t,off))
        allsites.append((t,off,name))
    print("")
# resolve getters -> object -> vtable -> method
print("=== resolve each getter ===")
cache={}
def resolve_getter(G):
    if G in cache: return cache[G]
    ins=list(md.disasm(bytes(IMG[G-BASE:G-BASE+0x60]),G))
    tgt=[]
    for i in ins:
        if i.mnemonic=="ldr" and len(i.operands)>=2:
            m=i.operands[1]
            if m.type==ARM_OP_MEM and m.mem.base==ARM_REG_PC:
                tgt.append(G+8+m.mem.disp)
    cache[G]=tgt
    return tgt
seen=set()
for t,off,name in allsites:
    if (t,off) in seen: continue
    seen.add((t,off))
    lits=resolve_getter(t)
    obj=None
    for L in reversed(lits):
        v=img32(L)
        if v and 0x40000000<=v<0x42000000:
            try:
                probe=int.from_bytes(bytes(uc.mem_read(v,4)),"little")
                obj=v; break
            except Exception: pass
    vt=u32(obj) if obj else None
    meth=u32(vt+off) if vt else None
    print("  getter 0x%08X  obj=0x%08X vt=0x%08X  vt[+0x%02X]=0x%08X"%(t,obj or 0,vt or 0,off,meth or 0))
