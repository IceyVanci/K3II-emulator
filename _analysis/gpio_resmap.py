
# -*- coding: utf-8 -*-
"""gpio_resmap.py - 全资源对象普查：每个"注册型构造器"的调用者 + 该函数里的 (资源id, MMIO地址) 常量

思路：注册型构造器 (17 个) 会把自己的 desc+0x1C 当 id 注册进注册表 #1。
它每个调用点前面都有一段"描述符填充"，里面的常量就是该资源的 (id, 寄存器地址集合)。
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
def func_end(f, span=0x1000):
    for b in range(f, min(f+span, BASE+N-8), 4):
        v=u32(b)
        if (v & 0x0FFF0000)==0x049D0000 and (v>>12)&0xF==0xD:  # pop {...,pc}
            return b+4
    return f+span
def callers(f):
    out=[]
    for i in range(len(words)):
        w=int(words[i]); site=BASE+i*4
        if (w>>24)==0xEB:
            imm=w & 0xFFFFFF
            if imm & 0x800000: imm-=0x1000000
            if site+8+imm*4==f: out.append(site)
    return sorted(out)

REGCTORS=[0x02028B44,0x0202A7CC,0x0202AA9C,0x0202C734,0x0202CE88,0x02030D00,0x02031BEC,
          0x02032878,0x02032DE0,0x02033BF8,0x02027960,0x020284F8,0x0203479C,0x02034B90,
          0x020351CC,0x0202F5D8,0x0202FB90]
print("="*100)
for c in REGCTORS:
    cs=callers(c)
    print("\n#### 构造器 0x%08X  调用点 %d: %s" % (c,len(cs)," ".join("0x%08X"%x for x in cs[:10])))
    for s in cs:
        f=func_start(s)
        print("   --- 调用点 0x%08X  所在函数 0x%08X ---" % (s,f or 0))
        if not f: continue
        end=min(func_end(f), s+0x100)
        mmio=[]; small=[]
        for a in range(f, end, 4):
            ins=insn_at(a)
            if ins is None: continue
            if ins.mnemonic=="ldr" and "[pc" in ins.op_str and "#" in ins.op_str:
                t=ins.op_str.split("#")[1]
                neg=t.startswith("-"); t=t.lstrip("-")
                try: imm=int(t.split("]")[0].strip(),0)
                except: continue
                if neg: imm=-imm
                v=rd32(a+8+imm) or 0
                if 0x20000000<=v<=0x3FFFFFFF or 0xD0000000<=v<=0xFFFFFFFF:
                    mmio.append((a,v))
                elif 0<v<0x800:
                    small.append((a,v))
            elif ins.mnemonic in ("mov","movw") and ins.op_str.startswith("r1,") and "#" in ins.op_str:
                try: v=int(ins.op_str.split("#")[1].strip(),0)
                except: v=None
                if v is not None and 0<v<0x800: small.append((a,v))
        print("      MMIO: " + " ".join("0x%08X"%v for _,v in mmio))
        print("      小常量: " + " ".join("%d"%v for _,v in small))
