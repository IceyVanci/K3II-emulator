
# -*- coding: utf-8 -*-
"""gpio_ids.py - 全镜像"资源 id 赋值点"普查：desc+0x1C setter 的所有调用点及其立即数"""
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
BXLR=0xE12FFF1E
setters={}
for i in range(len(words)-1):
    w=int(words[i])
    if int(words[i+1])!=BXLR: continue
    if (w & 0xFFF0F000)==0xE5801000:
        setter_off=w & 0xFFF
        if setter_off==0x1C: setters[BASE+i*4]=0x1C
print("[ids] desc+0x1C setter 实例 %d 个" % len(setters))
blsit=collections.defaultdict(list)
for i in range(len(words)):
    w=int(words[i]); site=BASE+i*4
    if (w>>24)==0xEB:
        imm=w & 0xFFFFFF
        if imm & 0x800000: imm-=0x1000000
        t=site+8+imm*4
        if t in setters: blsit[t].append(site)
print("[ids] 调用点 %d 个" % sum(len(v) for v in blsit.values()))
def back(site, reg, look=10):
    for k in range(1,look):
        a=site-4*k
        ins=insn_at(a)
        if ins is None: return None
        if ins.op_str.startswith(reg+","):
            if ins.mnemonic in ("mov","movw") and "#" in ins.op_str:
                try: return int(ins.op_str.split("#")[1].strip(),0)
                except: return None
            if ins.mnemonic=="ldr" and "[pc" in ins.op_str and "#" in ins.op_str:
                t=ins.op_str.split("#")[1].rstrip("]").strip()
                try: return rd32(a+8+int(t,0))
                except: return None
            return None
        if ins.mnemonic in ("bl","blx"): break
    return None
vals=collections.Counter(); rows=[]
for t,ss in blsit.items():
    for s in ss:
        v=back(s,"r1")
        if v is not None: vals[v]+=1
        rows.append((s,v,func_start(s)))
print("\n===== 资源 id 值分布（出现次数）=====")
for v,c in sorted(vals.items()):
    print("   id 0x%03X (%-4d) × %d" % (v,v,c))
print("\n===== 逐站明细（按 id 排序）=====")
for (s,v,f) in sorted(rows,key=lambda r:(r[1] if r[1] is not None else -1)):
    print("   id %-6s  站 0x%08X  函数 0x%08X" % (hex(v) if v is not None else "?", s, f or 0))
