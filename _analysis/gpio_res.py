
# -*- coding: utf-8 -*-
"""gpio_res.py - 枚举所有描述符字段 setter/getter 及调用序列 -> 资源对象的 (id, 引脚, 寄存器集合)

原理：setter 是 2 条指令的极小函数 (str r1,[r0,#imm]; bx lr)，getter 是 (ldr r0,[r0,#imm]; bx lr)。
全镜像扫这种模式 -> 得到全部副本；再对每个副本找 BL 调用点；按函数聚类得到构建序列。
"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import numpy as np
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG="_analysis/p0_image.bin"; BASE=0x02000000
data=open(IMG,"rb").read(); N=len(data)
words=np.frombuffer(data, dtype="<u4")
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def rd32(a):
    o=a-BASE
    return int.from_bytes(data[o:o+4],"little") if 0<=o<=N-4 else None
def u32(a):
    v=rd32(a); return 0 if v is None else v

BXLR=0xE12FFF1E
setters={}; getters={}
for i in range(len(words)-1):
    w=int(words[i]); nxt=int(words[i+1])
    if nxt!=BXLR: continue
    if (w & 0xFFF0F000)==0xE5801000:   setters[BASE+i*4]=w & 0xFFF
    elif (w & 0xFFF0F000)==0xE5900000: getters[BASE+i*4]=w & 0xFFF
print("[res] setter 实例 %d 个, getter 实例 %d 个" % (len(setters),len(getters)))
by_off=collections.defaultdict(list)
for a,o in setters.items(): by_off[o].append(a)
for o in sorted(by_off):
    print("   setter desc+0x%02X : %s" % (o, " ".join("0x%08X"%x for x in sorted(by_off[o]))))

blsit=collections.defaultdict(list)
for i in range(len(words)):
    w=int(words[i]); site=BASE+i*4
    if (w>>24)==0xEB:
        imm=w & 0xFFFFFF
        if imm & 0x800000: imm-=0x1000000
        t=site+8+imm*4
        if t in setters: blsit[t].append(site)
allsites=sorted(s for v in blsit.values() for s in v)
print("[res] setter 调用点 %d 个" % len(allsites))

def insn_at(a):
    for ins in md.disasm(data[a-BASE:a-BASE+4], a): return ins
    return None
def val_of_reg_preceding(site, reg="r1", look=14):
    a=site-4; k=0
    while a>=BASE and k<look:
        ins=insn_at(a)
        if ins is None: return None
        m,op=ins.mnemonic,ins.op_str
        if op.startswith(reg+","):
            if m=="ldr" and "[pc" in op:
                imm=int(op.split("#")[1].rstrip("]").strip(),0) if "#" in op else 0
                return rd32(a+8+imm)
            if m in ("mov","movw") and "#" in op:
                try: return int(op.split("#")[1].strip(),0)
                except: return None
            if m=="add":
                ps=[p.strip() for p in op.split(",")]
                if len(ps)>=3 and "#" in ps[-1]:
                    imm=int(ps[-1].lstrip("#"),0); base_r=ps[1]
                    a2=a-4; k2=0
                    while a2>=BASE and k2<20:
                        i2=insn_at(a2)
                        if i2 is None: break
                        if i2.op_str.startswith(base_r+","):
                            if i2.mnemonic=="ldr" and "[pc" in i2.op_str:
                                im=int(i2.op_str.split("#")[1].rstrip("]").strip(),0) if "#" in i2.op_str else 0
                                v=rd32(a2+8+im)
                                return None if v is None else v+imm
                            if i2.mnemonic in ("mov","movw") and "#" in i2.op_str:
                                try: return int(i2.op_str.split("#")[1].strip(),0)+imm
                                except: return None
                        if i2.mnemonic in ("bl","bx","push"): return None
                        a2-=4; k2+=1
                return None
            return None
        if m in ("bl","bx"): return None
        a-=4; k+=1
    return None
def func_start(a):
    for b in range(a, max(BASE,a-0x4000), -4):
        v=u32(b)
        if (v & 0xFFFF0000)==0xE92D0000: return b
    return None
def callers_of(f):
    out=[]
    if not f: return out
    for i in range(len(words)):
        w=int(words[i]); site=BASE+i*4
        if (w>>24)==0xEB:
            imm=w & 0xFFFFFF
            if imm & 0x800000: imm-=0x1000000
            if site+8+imm*4==f: out.append(site)
    return sorted(out)

groups=collections.defaultdict(list)
for s in allsites:
    f=func_start(s) or 0
    off=None
    for t in blsit:
        if s in blsit[t]: off=setters[t]; break
    groups[f].append((s,off,val_of_reg_preceding(s)))

print("\n===== 资源对象构建序列（按函数）=====")
for f in sorted(groups):
    rec=sorted(groups[f])
    ids=[v for (_,o,v) in rec if o==0x1C]
    pins=[v for (_,o,v) in rec if o==0x20]
    cl=callers_of(f)
    print("\n-- 函数 0x%08X  setter 调用 %d 次; 资源 id %s; 引脚 %s; BL 调用者 %d: %s" %
          (f,len(rec),ids,pins,len(cl)," ".join("0x%08X"%c for c in cl[:8])))
    for (s,o,v) in rec:
        vv = 0 if v is None else int(v)
        tag=""
        if o==0x1C: tag="  [资源 id 0x%X]" % vv
        elif o==0x20: tag="  [引脚 %d]" % vv
        elif 0x30000000 <= vv <= 0x3FFFFFFF: tag="  [MMIO]"
        print("     0x%08X  desc+0x%02X -> obj+0x%02X = 0x%08X%s" % (s,o,o+0x10,vv,tag))
