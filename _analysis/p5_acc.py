import struct, json, collections
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, arm
img = open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; END=BASE+len(img)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail=True; md.skipdata=True
PC=arm.ARM_REG_PC
d=json.load(open("_analysis/p5_index.json")); lit=d["lit"]
def in_ranges(v): return (0x30000000<=v<0x40000000) or (0xD0000000<=v<0xE0000000)
cands=[(s,r,v,t) for s,r,v,t in lit if in_ranges(v)]
acc=collections.defaultdict(list)
WINDOW=0x300
for site,sreg,val,pool in cands:
    regs={sreg:val}; n=0
    for i in md.disasm(img[site-BASE: site-BASE+WINDOW], site):
        if i.id==0: continue
        n+=1
        m=i.mnemonic
        try: ops=i.operands
        except Exception: break
        if len(ops)>=2 and ops[1].type==3 and ops[1].mem.base in regs:
            b=ops[1].mem.base
            k = "W" if (m.startswith("str") or m.startswith("stm")) else ("R" if (m.startswith("ldr") or m.startswith("ldm")) else None)
            if k:
                w = 1 if m.endswith("b") else (2 if (m.endswith("h") or m.endswith("sh") or m.endswith("sb")) else 4)
                acc[regs[b]].append((i.address,k,ops[1].mem.disp,w))
        try: rw,rr=i.regs_access()
        except Exception: rw,rr=[],[]
        newc={}
        if m=="mov" and len(ops)==2 and ops[0].type==1 and ops[1].type==1 and ops[1].reg in regs:
            newc[ops[0].reg]=regs[ops[1].reg]
        elif m in ("add","sub") and len(ops)==3 and ops[0].type==1 and ops[0].reg==ops[1].reg and ops[2].type==2 and ops[1].reg in regs:
            newc[ops[0].reg]=(regs[ops[1].reg]+(ops[2].imm if m=="add" else -ops[2].imm))&0xFFFFFFFF
        elif m=="ldr" and len(ops)==2 and ops[0].type==1 and ops[1].type==3 and ops[1].mem.base==PC:
            t=(i.address+8+ops[1].mem.disp)&0xFFFFFFFF
            if BASE<=t<END-3:
                v2=struct.unpack_from("<I",img,t-BASE)[0]
                if in_ranges(v2): newc[ops[0].reg]=v2
        for r in rw:
            if r==PC: continue
            if r in regs and r not in newc: del regs[r]
        regs.update(newc)
        if m in ("b","bl","blx","bx") or m=="pop" or (ops and ops[0].type==1 and ops[0].reg==PC and m!="bl" and m!="blx"): break
        if n>48: break
rows=sorted(((len(v),k) for k,v in acc.items()), reverse=True)
print("bases with accesses:", len(acc), " total accesses:", sum(len(v) for v in acc.values()))
print()
print("=== TOP 25 by access count ===")
for n,v in rows[:25]:
    lst=sorted(set(p for p,k,o,w in acc[v]))
    print("  0x%08X  n=%-3d distinct_pc=%d" % (v,n,len(lst)))
    seen=0
    for p,k,o,w in sorted(acc[v]):
        if seen<18: print("        %08X  %s w%d  off=0x%X" % (p,"WR" if k=="W" else "RD",w,o)); seen+=1
json.dump({"%08X"%k:[list(x) for x in v] for k,v in acc.items()}, open("_analysis/p5_acc.json","w"))
print()
print("=== ALL bases (addr asc) ===")
for n,v in sorted(rows, key=lambda r:r[1]):
    offs=sorted(set(o for p,k,o,w in acc[v]))
    print("  0x%08X n=%-3d offs=%s" % (v,n," ".join("%X"%o for o in offs[:12])+(" ..." if len(offs)>12 else "")))
