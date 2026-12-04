
import json, collections
G=json.load(open('_analysis/re_f9_getters.json',encoding='utf-8'))
rows=[]
for k,v in G.items():
    rows.append((int(k,16), sorted(v["addrs"]), v["rw"], v["callers"], v["field"]))
# L2 callers: need bl index; reuse saved? recompute cheaply from re_f5 groups is not enough. Use previous run's data file
import bisect, array
from capstone import *
IMG=open('_analysis/p0_image.bin','rb').read(); BASE=0x02000000; LEN=len(IMG)
arr=array.array('I'); arr.frombytes(IMG[:LEN//4*4]); n=len(arr)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
def w32(va):
    o=va-BASE
    return int.from_bytes(IMG[o:o+4],'little') if 0<=o<=LEN-4 else None
def is_term(w):
    if w is None: return False
    return w==0xE12FFF1E or (w&0xFFFF8000)==0xE8BD8000 or w==0xE1A0F00E or (w&0x0FD08000)==0x08908000
cands=set(); bl=collections.defaultdict(list)
for i in range(n):
    w=arr[i]; a=BASE+i*4
    if (w & 0xFFFF4000)==0xE92D4000: cands.add(a)
    if is_term(w): cands.add(a+4)
    if (w>>24)==0xEB:
        imm=w&0xFFFFFF
        if imm&0x800000: imm-=0x1000000
        t=a+8+(imm<<2)
        if BASE<=t<BASE+LEN: bl[t].append(a)
cands=sorted(cands)
def fe(pc,mw=0x2000):
    i=bisect.bisect_right(cands,pc)-1
    if i<0: return None
    e=cands[i]
    return e if pc-e<=mw else None
BLOCKS=[(0x20000000,0x20001000,"0x20000000 主控/通道A"),
        (0x20001000,0x20002000,"0x20001000 通道组(4ch A)"),
        (0x20002000,0x20003000,"0x20002000 低压/模拟"),
        (0x20003000,0x20004000,"0x20003000 通道组B"),
        (0x20004000,0x20005000,"0x20004000 通道组C"),
        (0x20005000,0x20006000,"0x20005000 状态/通道组D"),
        (0x20020000,0x20021000,"0x20020000 前端(pipe0)"),
        (0x20021000,0x20022000,"0x20021000 前端(pipe1)"),
        (0x20022000,0x20023000,"0x20022000 前端(pipe2)"),
        (0x20800000,0x20830000,"0x20800000 显示控制器")]
print("== 区块聚合 ==")
for lo,hi,name in BLOCKS:
    sel=[r for r in rows if lo<=min(r[1])<hi]
    if not sel: continue
    regs=sum(len(r[1]) for r in sel)
    rw=collections.Counter(r[2] for r in sel)
    ents=[r[0] for r in sel]
    l1=set()
    for r in sel: l1.update(r[3])
    l2=set()
    for c in l1:
        for s in bl.get(c,[]):
            e=fe(s)
            if e and e not in l1: l2.add(e)
    print("%-26s 组=%3d 寄存器=%3d %s 入口 %08X..%08X L1=%s L2=%s"%(name,len(sel),regs,dict(rw),
       min(ents),max(ents),
       ",".join("%08X"%c for c in sorted(l1)[:6]), ",".join("%08X"%c for c in sorted(l2)[:6])))
print()
tot=sum(len(r[1]) for r in rows)
print("总计: 组=%d 寄存器=%d"%(len(rows),tot))
img=[r for r in rows if 0x20000000<=min(r[1])<0x20030000]
print("成像配置区块 0x20000000-0x2002FFFF: 组=%d 寄存器=%d"%(len(img),sum(len(r[1]) for r in img)))
print()
print("== 寄存器数最多的组 ==")
for r in sorted(rows,key=lambda r:-len(r[1]))[:22]:
    print("  %08X n=%2d %s %08X..%08X L1=%s"%(r[0],len(r[1]),r[2],min(r[1]),max(r[1]),
        ",".join("%08X"%c for c in r[3][:4])))
