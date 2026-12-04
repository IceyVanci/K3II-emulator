
# -*- coding: utf-8 -*-
"""gpio_regwho.py - 谁以哪个 id 注册进注册表 #1（0x02026AA4 / 0x02026B78 的调用点 + id 立即数）"""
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
for api in (0x02026AA4, 0x02026B78):
    cs=callers(api)
    print("\n########## 注册 API 0x%08X 调用点 %d ##########" % (api,len(cs)))
    ids=collections.Counter()
    rows=[]
    for s in cs:
        i=back(s,"r1")
        if i is not None: ids[i]+=1
        rows.append((s,i,func_start(s)))
    print("  id 分布: " + ", ".join("0x%X×%d"%(k,v) for k,v in sorted(ids.items())))
    for (s,i,f) in rows:
        print("   站 0x%08X  id=%-5s  函数 0x%08X" % (s, hex(i) if i is not None else "?", f or 0))
