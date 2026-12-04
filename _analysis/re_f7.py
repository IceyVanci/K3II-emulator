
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
cands=set()
bl_index=collections.defaultdict(list)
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
def dec(a0,count):
    out=[]; a=a0
    for _ in range(count):
        g=None
        for ins in md.disasm(IMG[a-BASE:a-BASE+4],a,1): g=ins
        if g is None: break
        out.append(g); a+=4
    return out
def find_entry(pc,maxwin=0x1000):
    i=bisect.bisect_right(cands,pc)-1
    if i<0: return None
    e=cands[i]
    return e if pc-e<=maxwin else None
def insns_of(entry,maxn=400):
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
getset=set(getters)
COND_BRANCHES=('b','bl','bx','blx')
def cmpinfo(ins):
    m=ins.mnemonic
    if m in ('cmp','cmn','tst','teq'):
        o=ins.operands
        imm=None
        if len(o)>1 and o[1].type==ARM_OP_IMM: imm=o[1].imm
        elif len(o)>1 and o[1].type==ARM_OP_REG: imm=None
        return (m,imm,ins.op_str)
    return None
rows=[]
for ge,rec in getters.items():
    sites=bl_index.get(ge,[])
    for s in sites:
        w=dec(s,14)
        if len(w)<2: continue
        # find compare of r0 in window 1..12
        found=None
        for j in range(1,len(w)):
            ci=cmpinfo(w[j])
            if ci and ci[0] in ('cmp','tst','teq','cmn') and 'r0' in w[j].op_str.split(',')[0]:
                # conditional branch within next 3
                br=None
                for k in range(j+1,min(j+4,len(w))):
                    mm=w[k].mnemonic
                    if mm.startswith('b') and mm not in ('bic','bfi','bfc','bics','bl','bx','blx','bxj'):
                        br=w[k]; break
                found=(j,ci,br); break
        # also detect loop back: branch target <= s
        loop=None
        for j in range(1,len(w)):
            mm=w[j].mnemonic
            if mm.startswith('b') and mm not in ('bic','bfi','bfc','bics','bx','bl','blx','bxj'):
                tgt=None
                for op in w[j].operands:
                    if op.type==ARM_OP_IMM: tgt=op.imm
                if tgt is not None and tgt<=s: loop=(w[j].address,mm,tgt)
        if found or loop:
            caller=find_entry(s)
            rows.append({"getter":ge,"addr":rec["addrs"],"site":s,"caller":caller,
                         "cmp":(found[1] if found else None),
                         "branch":("%s %s"%(found[2].mnemonic,found[2].op_str) if found and found[2] else None),
                         "loop":("%08X %s -> %08X"%loop if loop else None),
                         "text":["%08X %s %s"%(x.address,x.mnemonic,x.op_str) for x in w[:10]]})
print("cond sites",len(rows))
for r in sorted(rows,key=lambda r:r["addr"][0])[:200]:
    print("%-10s getter %08X caller %s | %s | br=%s loop=%s"%(
        ",".join("%08X"%a for a in r["addr"][:2]), r["getter"],
        ("%08X"%r["caller"]) if r["caller"] else "?", r["cmp"], r["branch"], r["loop"]))
json.dump(rows, open('_analysis/re_f7_conds.json','w'), indent=1)
