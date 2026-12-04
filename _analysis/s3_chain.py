
"""s3_chain.py —— 用 trace 里实际出现过的 PC 建调用点表（快），重建活动调用链。"""
import sys, bisect, collections, json
from array import array
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE=0x02000000; IMG=open("_analysis/p0_image.bin","rb").read()
MD=Cs(CS_ARCH_ARM,CS_MODE_ARM)

def load(tag):
    raw=open("_analysis/s3_trace_%s.bin"%tag,"rb").read(); n=len(raw)//12
    P=array('I');S=array('I');L=array('I')
    P.frombytes(raw[:4*n]); S.frombytes(raw[4*n:8*n]); L.frombytes(raw[8*n:])
    return P,S,L,json.load(open("_analysis/s3_meta_%s.json"%tag))

def decode_pc(a):
    o=a-BASE
    if o<0 or o+4>len(IMG): return None
    d=list(MD.disasm(IMG[o:o+4],a))
    return d[0] if d else None

tag = sys.argv[1] if len(sys.argv)>1 else "20"
P,SP,LR,meta = load(tag)
N=len(P)
uniq=set(P)
CSITES={}
for a in uniq:
    i=decode_pc(a)
    if i and i.mnemonic in ("bl","blx") and i.op_str.startswith("#"):
        CSITES[a]=int(i.op_str[1:],16)
print("trace 内不同 PC=%d，其中调用点=%d" % (len(uniq), len(CSITES)))
def dis1(a):
    i=decode_pc(a)
    return ("%08X  %-7s %s"%(a,i.mnemonic,i.op_str)) if i else "<%08X>"%a
occ=collections.defaultdict(list)
for i,a in enumerate(P): occ[a].append(i)
callidx=[i for i,a in enumerate(P) if a in CSITES]

def chain(cur, label, maxf=12):
    print("\n=== %s（trace idx %d）的活动调用链 ===" % (label,cur))
    cur=cur
    for d in range(maxf):
        found=None
        for j in reversed(callidx):
            if j>cur: continue
            lst=occ.get(P[j]+4)
            act=True
            if lst:
                k=bisect.bisect_right(lst,cur)-1
                act = not (k>=0 and lst[k]>j)
            if act: found=j; break
        if found is None:
            print("   -- 到顶"); break
        print("   帧%-2d 调用点 %s  -> %08X   返回地址 %08X  sp=%08X  (idx %d)"
              % (d, dis1(P[found]), CSITES[P[found]], P[found]+4, SP[found], found))
        cur=found-1
    return

# (1) 崩溃停止点
chain(N-1, "停止点 PC=%08X LR=%08X SP=%08X" % (meta["regs"]["pc"], meta["regs"]["lr"], meta["regs"]["sp"]), 10)
# (2) LV 第一次阻塞点（phase1 里 r0=LV TCB 的 K_block）
blk=[e for e in meta["events"] if e[4]==0x0213F3D8 and e[6]==0x409FBFC8]
print("\nLV 阻塞事件:", [(e[0],"%08X"%e[5],"%08X"%e[6],"%08X"%e[7],"%08X"%e[8]) for e in blk])
if blk:
    i0=blk[0][0]
    print("\n=== LV 阻塞点之前 26 条 ===")
    for i in range(max(0,i0-26), i0+2):
        tagm = "   [BL->%08X]"%CSITES[P[i]] if P[i] in CSITES else ""
        print("   #%-6d %s%s   sp=%08X lr=%08X"%(i,dis1(P[i]),tagm,SP[i],LR[i]))
    chain(i0, "LV 阻塞点 K_block idx=%d" % i0, 10)
