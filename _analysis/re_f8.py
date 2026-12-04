
import json, collections, bisect, array
from capstone import *
from capstone.arm import *
IMG=open('_analysis/p0_image.bin','rb').read(); BASE=0x02000000; LEN=len(IMG)
arr=array.array('I'); arr.frombytes(IMG[:LEN//4*4]); n=len(arr)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
def w32(va):
    o=va-BASE
    return int.from_bytes(IMG[o:o+4],'little') if 0<=o<=LEN-4 else None
def is_term(w):
    if w is None: return False
    return w==0xE12FFF1E or (w&0xFFFF8000)==0xE8BD8000 or w==0xE1A0F00E or (w&0x0FD08000)==0x08908000
cands=set(); bl_index=collections.defaultdict(list)
for i in range(n):
    w=arr[i]; a=BASE+i*4
    if (w & 0xFFFF4000)==0xE92D4000: cands.add(a)
    if is_term(w): cands.add(a+4)
    if (w>>24)==0xEB:
        imm=w&0xFFFFFF
        if imm&0x800000: imm-=0x1000000
        t=a+8+(imm<<2)
        if BASE<=t<BASE+LEN: bl_index[t].append(a)
cands=sorted(cands)
def find_entry(pc,maxwin=0x2000):
    i=bisect.bisect_right(cands,pc)-1
    if i<0: return None
    e=cands[i]
    return e if pc-e<=maxwin else None
def dec(a0,count):
    out=[]; a=a0
    for _ in range(count):
        g=None
        for ins in md.disasm(IMG[a-BASE:a-BASE+4],a,1): g=ins
        if g is None: break
        out.append(g); a+=4
    return out
def func_insns(entry,maxn=900):
    out=[]; a=entry
    while len(out)<maxn:
        g=None
        for ins in md.disasm(IMG[a-BASE:a-BASE+4],a,1): g=ins
        if g is None: break
        out.append(g)
        if is_term(w32(a)): break
        a+=4
    return out
G=json.load(open('_analysis/re_f5_groups.json',encoding='utf-8'))
getters={int(k,16):v for k,v in G.items()}

def field_of(entry):
    """extract read/write field description from accessor body"""
    txt=[]; rw='R'
    for s in getters[entry]["text"]:
        p=s.split(' ',2)
        mn=p[1] if len(p)>1 else ''
        op=p[2] if len(p)>2 else ''
        if mn in ('str','strd','strh','strb'): rw='W' if rw=='R' else 'RW'
        if mn in ('ldr','ldrd','ldrh','ldrb'): pass
        if mn in ('ubfx','bfi','bfc','bic','and','orr','mov','cmp','tst','lsl','lsr','movw'):
            txt.append(mn+' '+op)
    return rw, txt

def branch_target(ins):
    for op in ins.operands:
        if op.type==ARM_OP_IMM: return op.imm
    return None
IS_BR=set(['b','beq','bne','bcs','bcc','bmi','bpl','bvs','bvc','bhi','bls','bge','blt','bgt','ble','blo','bhs'])
rows=[]
for ge,rec in getters.items():
    rw,fld=field_of(ge)
    callers=[]
    for s in bl_index.get(ge,[]):
        ce=find_entry(s)
        callers.append((ce if ce else 0, s))
    rows.append({"getter":ge,"addrs":rec["addrs"],"n":len(rec["addrs"]),"rw":rw,"field":fld,
                 "insn":rec["n_insn"],"callers":[c[0] for c in callers],"sites":[c[1] for c in callers]})
json.dump(rows, open('_analysis/re_f8_getters.json','w'), indent=1)
# family aggregation by address high byte
fam=collections.defaultdict(lambda: {"n":0,"regs":0,"rws":collections.Counter(),"entries":[],"callers":set()})
for r in rows:
    lo=min(r["addrs"]); hi=max(r["addrs"])
    key=(lo>>8)<<8
    f=fam[key]; f["n"]+=1; f["regs"]+=r["n"]; f["rws"][r["rw"]]+=1
    f["entries"].append(r["getter"])
    for c in r["callers"]:
        if c: f["callers"].add(c)
print("== families (by 0x100 block) ==")
for k in sorted(fam):
    f=fam[k]
    print("%08X: getters=%3d regs=%3d rw=%s  entries %08X..%08X callers=%d"%(
        k,f["n"],f["regs"],dict(f["rws"]),min(f["entries"]),max(f["entries"]),len(f["callers"])))
print()
print("== rw distribution ==", collections.Counter(r["rw"] for r in rows))
print()
print("== getters reachable from imaging/LV-range callers (0x026xxxxx) ==")
sel=[r for r in rows if any(0x02600000<=c<0x02680000 for c in r["callers"] if c)]
print("count",len(sel))
for r in sorted(sel,key=lambda r:-r["n"])[:40]:
    print("  %08X n=%d %s %s callers=%s"%(r["getter"],r["n"],r["rw"],";".join(r["field"]),
        ",".join("%08X"%c for c in sorted(set(r["callers"])))))
