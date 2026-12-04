
import json, collections, bisect, array
from capstone import *
from capstone.arm import *
IMG=open('_analysis/p0_image.bin','rb').read(); BASE=0x02000000
arr=array.array('I'); arr.frombytes(IMG[:len(IMG)//4*4]); n=len(arr)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
def w32(va):
    o=va-BASE
    return int.from_bytes(IMG[o:o+4],'little') if 0<=o<=len(IMG)-4 else None
def is_term_word(w):
    if w is None: return False
    if w==0xE12FFF1E: return True
    if (w & 0xFFFF8000)==0xE8BD8000: return True
    if w==0xE1A0F00E: return True
    if (w & 0x0FD08000)==0x08908000: return True
    return False
cands=set(); push_lr=set(); bl_sites=[]
for i in range(n):
    w=arr[i]; a=BASE+i*4
    if (w & 0xFFFF4000)==0xE92D4000: push_lr.add(a)
    if is_term_word(w): cands.add(a+4)
    if (w>>24)==0xEB:
        imm=w&0xFFFFFF
        if imm&0x800000: imm-=0x1000000
        bl_sites.append((a, a+8+(imm<<2)))
cands|=push_lr; cands=sorted(cands)
bl_index=collections.defaultdict(list)
for s,t in bl_sites: bl_index[t].append(s)

def decode_to(a0,a1):
    out=[]; a=a0
    while a<a1:
        g=None
        for ins in md.disasm(IMG[a-BASE:a-BASE+4],a,1): g=ins
        if g is None: return out,False
        out.append(g); a+=4
    return out,True
def find_entry(pc):
    i=bisect.bisect_right(cands,pc)-1; tried=0
    while i>=0 and pc-cands[i]<=0x400 and tried<60:
        e=cands[i]; tried+=1
        if e==pc: return e,0
        insns,ok=decode_to(e,pc)
        if ok and len(insns)==(pc-e)//4:
            bad=False
            for x in insns:
                if x.address>=pc: break
                if is_term_word(w32(x.address)): bad=True; break
            if not bad: return e,pc-e
        i-=1
    return None,None
def body(entry,limit=500):
    out=[]; a=entry
    while len(out)<limit:
        g=None
        for ins in md.disasm(IMG[a-BASE:a-BASE+4],a,1): g=ins
        if g is None: break
        out.append(g); a+=4
        if is_term_word(w32(g.address)): break
    return out

prof=json.load(open('_analysis/lv_supply_profile.json',encoding='utf-8'))['sat']
bypc=collections.defaultdict(list)
for a,(pc,w) in prof.items(): bypc[int(pc,16)].append(int(a,16))
pc2e={}; fails=[]
for pc in sorted(bypc):
    e,d=find_entry(pc); pc2e[pc]=(e,d)
    if e is None: fails.append(pc)
print("PCs",len(bypc),"fails",len(fails),[hex(x) for x in fails])
groups=collections.defaultdict(lambda: {"addrs":set(),"pcs":set()})
for pc,addrs in bypc.items():
    e=pc2e[pc][0]
    if e is None: continue
    groups[e]["addrs"].update(addrs); groups[e]["pcs"].add(pc)

def meminfo(ins):
    for op in ins.operands:
        if op.type==ARM_OP_MEM: return op
    return None
def ins_at(a):
    for ins in md.disasm(IMG[a-BASE:a-BASE+4],a,1): return ins
    return None

R=ARM_REG_R0
def rname(r):
    try: return md.reg_name(r)
    except Exception: return str(r)
out={}
for e,g in groups.items():
    insns=body(e)
    rec={"n_regs":len(g["addrs"]),"addrs":sorted(g["addrs"]),"n_insn":len(insns),
         "text":["%08X %s %s"%(i.address,i.mnemonic,i.op_str) for i in insns]}
    # per-pc access info
    acc=[]
    for pc in sorted(g["pcs"]):
        ins=ins_at(pc)
        m=meminfo(ins) if ins else None
        acc.append({"pc":pc,"ins":("%s %s"%(ins.mnemonic,ins.op_str)) if ins else None,
                    "base":rname(m.mem.base) if m else None,
                    "disp":(m.mem.disp if m else None),
                    "kind":("R" if ins and ins.mnemonic.startswith("ld") else ("W" if ins and ins.mnemonic.startswith("st") else "?"))})
    rec["acc"]=acc
    # static accesses grouped by base reg
    static=collections.defaultdict(list)
    for ins in insns:
        m=meminfo(ins)
        if not m: continue
        b=rname(m.mem.base)
        if ins.mnemonic.startswith(("ld","st")):
            static[b].append((ins.address,ins.mnemonic,m.mem.disp))
    rec["static"]={k:v for k,v in static.items()}
    # extraction info
    ext=[]
    for ins in insns:
        if ins.mnemonic in ("ubfx","sbfx","and","bfi","bfc","bic","orr","movw","cmp","tst","mov"):
            imms=[op.imm for op in ins.operands if op.type==ARM_OP_IMM]
            if imms or ins.mnemonic in ("ubfx","sbfx","bfi"):
                ext.append((ins.address,ins.mnemonic,ins.op_str))
    rec["ext"]=ext
    # callers
    cl=bl_index.get(e,[]); rec["callers"]=cl[:20]
    ce=set()
    for s in cl:
        v=pc2e.get(s,(None,))[0] if s in pc2e else find_entry(s)[0]
        if v: ce.add(v)
    rec["caller_entries"]=sorted(ce)[:12]
    out[e]=rec
json.dump({hex(k):v for k,v in out.items()}, open('_analysis/re_f5_groups.json','w'), indent=1)
print("groups",len(out))
# summary print
for e,rec in sorted(out.items()):
    a=rec["addrs"]
    print("%08X n=%3d insn=%3d addr=%08X..%08X acc=%s"%(e,rec["n_regs"],rec["n_insn"],a[0],a[-1],
        ";".join("%s@%s%s"%(x["kind"],x["base"],("+%#x"%x["disp"]) if isinstance(x["disp"],int) and x["disp"] else "") for x in rec["acc"])))
