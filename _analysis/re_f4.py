
import json, collections, bisect, array, sys
from capstone import *
from capstone.arm import *
IMG=open('_analysis/p0_image.bin','rb').read(); BASE=0x02000000
arr=array.array('I'); arr.frombytes(IMG[:len(IMG)//4*4]); n=len(arr)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True

def w32(va):
    o=va-BASE
    return int.from_bytes(IMG[o:o+4],'little') if 0<=o<=len(IMG)-4 else None
def is_term_word(w):
    if w==0xE12FFF1E: return True
    if (w & 0xFFFF8000)==0xE8BD8000: return True
    if w==0xE1A0F00E: return True
    if (w & 0x0FD08000)==0x08908000: return True
    return False
cands=set()
push_lr=set()
for i in range(n):
    w=arr[i]; a=BASE+i*4
    if (w & 0xFFFF4000)==0xE92D4000: push_lr.add(a)
    if is_term_word(w): cands.add(a+4)
cands |= push_lr
cands=sorted(cands); cand_set=set(cands)
print("cand entries",len(cands))

def disasm(a0,a1,limit=400):
    out=[]
    a=a0
    while a<a1 and len(out)<limit:
        got=False
        for ins in md.disasm(IMG[a-BASE:a-BASE+4],a,1): out.append(ins); got=True
        if not got: return out, False
        a+=4
    return out, (a>=a1)

def find_entry(pc):
    i=bisect.bisect_right(cands,pc)-1
    tried=0
    while i>=0 and pc-cands[i]<=0x400 and tried<40:
        e=cands[i]; tried+=1
        if e==pc: return e,0
        insns,ok=disasm(e,pc)
        if ok and len(insns)==(pc-e)//4 and not any(is_term_word(int.from_bytes(IMG[(x.address-BASE):(x.address-BASE)+4],'little')) for x in insns[:-1]+[insns[-1]] if x.address<pc and is_term_word(int.from_bytes(IMG[(x.address-BASE):(x.address-BASE)+4],'little')) and x.address<pc):
            pass
        if ok and len(insns)==(pc-e)//4:
            # ensure no terminator strictly inside [e,pc)
            bad=False
            for x in insns:
                if x.address>=pc: break
                ww=int.from_bytes(IMG[(x.address-BASE):(x.address-BASE)+4],'little')
                if is_term_word(ww) and x.address<pc: bad=True; break
            if not bad: return e, pc-e
        i-=1
    return None,None

prof=json.load(open('_analysis/lv_supply_profile.json',encoding='utf-8'))['sat']
bypc=collections.defaultdict(list)
for a,(pc,w) in prof.items(): bypc[int(pc,16)].append(int(a,16))
pc2e={}
fails=[]
for pc in sorted(bypc):
    e,d=find_entry(pc)
    pc2e[pc]=(e,d)
    if e is None: fails.append(pc)
print("resolve fails",len(fails),[hex(x) for x in fails[:12]])
groups=collections.defaultdict(list)
for pc,addrs in bypc.items():
    e=pc2e[pc][0]
    groups[e].extend([(a,pc) for a in addrs])
print("groups",len(groups))
rows=[]
for e,lst in groups.items():
    addrs=sorted({a for a,_ in lst})
    rows.append((e,len(addrs),len(lst),addrs[0],addrs[-1]))
rows.sort(key=lambda r:-r[1])
print("entry      #reg  #pcs  range")
for e,c1,c2,lo,hi in rows:
    print("  %08X  %4d  %4d  %08X..%08X"%(e,c1,c2,lo,hi))
json.dump({"pc2e":{hex(k):[hex(v[0]),v[1]] for k,v in pc2e.items()},
           "groups":{hex(e):sorted({a for a,_ in lst}) for e,lst in groups.items()}},
          open('_analysis/re_f4_groups.json','w'))
print("saved")
