
# -*- coding: utf-8 -*-
"""gpio_regprov.py - 注册表 #1 (单例 0x40006944) 的注册点普查：id -> 被注册对象
注册 API = 0x02026C48(reg, id, obj)；查找 = 0x02026CB0(reg, id)。
对每个调用点，回溯 r1(立即数 id) 与 r2(对象来源)，并打印同函数内出现的 MMIO 字面量。
"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import numpy as np
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG="_analysis/p0_image.bin"; BASE=0x02000000
data=open(IMG,"rb").read(); N=len(data)
words=np.frombuffer(data, dtype="<u4"); md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def rd32(a):
    o=a-BASE
    return int.from_bytes(data[o:o+4],"little") if 0<=o<=N-4 else None
def u32(a):
    v=rd32(a); return 0 if v is None else v
def insn_at(a):
    for ins in md.disasm(data[a-BASE:a-BASE+4], a): return ins
    return None
def func_start(a):
    for b in range(a, max(BASE,a-0x4000), -4):
        if (u32(b) & 0xFFFF0000)==0xE92D0000: return b
    return None
def callers(f):
    out=[]
    for i in range(len(words)):
        w=int(words[i]); site=BASE+i*4
        if (w>>24)==0xEB:
            imm=w & 0xFFFFFF
            if imm & 0x800000: imm-=0x1000000
            if site+8+imm*4==f: out.append(site)
    return sorted(out)
def back(site, reg, look=8):
    for k in range(1,look):
        a=site-4*k
        ins=insn_at(a)
        if ins is None: return None,"?"
        if ins.op_str.startswith(reg+","):
            return ("0x%08X: %s %s" % (a,ins.mnemonic,ins.op_str)), (ins.op_str)
        if ins.mnemonic in ("bl","blx"): break
    return None,"?"
def mmio_in(f, span=0x600):
    """函数体内被 LDR 物化的 0x3/D/F 段常量"""
    out=[]
    if not f: return out
    for a in range(f, min(f+span, BASE+N-8), 4):
        ins=insn_at(a)
        if ins is None: continue
        if ins.mnemonic=="ldr" and "[pc" in ins.op_str and "#" in ins.op_str:
            t=ins.op_str.split("#")[1]
            neg=t.startswith("-"); t=t.lstrip("-")
            try: imm=int(t.split("]")[0].strip(),0)
            except: continue
            if neg: imm=-imm
            v=rd32(a+8+imm) or 0
            if 0x30000000<=v<=0x3FFFFFFF or 0xD0000000<=v<=0xDFFFFFFF or 0xF0000000<=v<=0xFFFFFFFF:
                out.append((a,v))
    return out

REG_API=0x02026C48
cs=callers(REG_API)
print("注册 API 0x%08X 的调用点 %d 个" % (REG_API,len(cs)))
grp=collections.defaultdict(list)
for s in cs: grp[func_start(s) or 0].append(s)
for f in sorted(grp):
    print("\n=== 函数 0x%08X  (%d 个注册点) ===" % (f,len(grp[f])))
    mm=mmio_in(f)
    if mm:
        print("   函数内 MMIO 字面量: " + "  ".join("0x%08X@0x%08X"%(v,a) for a,v in mm[:10])
              + (" ..." if len(mm)>10 else ""))
    for s in grp[f]:
        idtxt,ops=back(s,"r1")
        objtxt,_=back(s,"r2",10)
        print("   站 0x%08X  r1<=%s   r2<=%s" % (s,idtxt,objtxt))
