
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
G=json.load(open('_analysis/re_f5_groups.json',encoding='utf-8'))
getters={int(k,16):v for k,v in G.items()}
def body(entry):
    out=[];a=entry
    while True:
        g=None
        for ins in md.disasm(IMG[a-BASE:a-BASE+4],a,1): g=ins
        if g is None: break
        out.append(g)
        if is_term(w32(a)): break
        a+=4
        if len(out)>600: break
    return out
out={}
for ge,rec in getters.items():
    b=body(ge)
    hl=hs=False; fld=[]
    for ins in b:
        m=ins.mnemonic
        if m in ('ldr','ldrd','ldrh','ldrb','ldrsh','ldrsb'): hl=True
        if m in ('str','strd','strh','strb'): hs=True
        if m in ('ubfx','sbfx','bfi','bfc','bic','and','orr','movw','mov','cmp','tst'):
            fld.append(m+' '+ins.op_str)
    rw=('RW' if (hl and hs) else ('R' if hl else 'W'))
    calls=[(find_entry(s),s) for s in bl_index.get(ge,[])]
    out[ge]={"addrs":rec["addrs"],"rw":rw,"field":fld,"insn":len(b),"callers":sorted({c for c,_ in calls if c})}
json.dump({hex(k):v for k,v in out.items()}, open('_analysis/re_f9_getters.json','w'), indent=1)
print("rw dist",collections.Counter(v["rw"] for v in out.values()))
# family view
fam=collections.defaultdict(lambda: {"g":0,"r":0,"rw":collections.Counter(),"callers":collections.Counter()})
for ge,v in out.items():
    key=(min(v["addrs"])>>8)<<8
    f=fam[key]; f["g"]+=1; f["r"]+=len(v["addrs"]); f["rw"][v["rw"]]+=1
    for c in v["callers"]: f["callers"][c]+=1
for k in sorted(fam):
    f=fam[k]
    print("%08X g=%2d r=%3d %s callers=%s"%(k,f["g"],f["r"],dict(f["rw"]),
        ",".join("%08X(%d)"%(c,cnt) for c,cnt in f["callers"].most_common(4))))
print()
# for each family, caller->its callers (2nd level)
def up(fn,depth=2):
    res={fn:0}
    frontier=[fn]
    for d in range(depth):
        nxt=[]
        for f in frontier:
            for s in bl_index.get(f,[]):
                e=find_entry(s)
                if e and e not in res: res[e]=d+1; nxt.append(e)
        frontier=nxt
    return res
for k in sorted(fam):
    cs=list(fam[k]["callers"])
    if not cs: continue
    ups=collections.Counter()
    for c in cs:
        for kk,vv in up(c,2).items():
            if kk!=c: ups[kk]+=1
    print("fam %08X <- callers %s ; L2 %s"%(k,",".join("%08X"%c for c in cs),
        ",".join("%08X"%c for c,_ in ups.most_common(6))))
