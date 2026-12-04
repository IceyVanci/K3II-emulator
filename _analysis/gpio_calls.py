
# -*- coding: utf-8 -*-
"""gpio_calls.py - 三个 GPIO 读写助手的全部调用点：对象来源表达式 + 所在函数 + 邻近 MMIO 常量"""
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
def callers_of(f):
    out=[]
    for i in range(len(words)):
        w=int(words[i]); site=BASE+i*4
        if (w>>24)==0xEB:
            imm=w & 0xFFFFFF
            if imm & 0x800000: imm-=0x1000000
            if site+8+imm*4==f: out.append(site)
    return sorted(out)

HELP={0x0202C85C:"bic(清位,写1组)",0x0202C874:"orr(置位)",0x0202C88C:"读位(低有效返回1)",
      0x0202C8A8:"读位(高有效返回1)",0x0202C8E0:"bic via +0x14",0x0202C8F8:"orr via +0x14",
      0x0202C8C0:"orr via +0x14"}
print("===== 0x01000000 段是否可物化（决定缺失模块能否静态恢复）=====")
hits=[ (v, BASE+int(i)*4) for i,v in enumerate(words) if 0x01000000<=int(v)<0x01100000 ]
print("  0x01000000..0x010FFFFF 的字面量出现 %d 次" % len(hits))
for v,a in hits[:15]: print("     值 0x%08X @0x%08X" % (v,a))
lf=collections.Counter()
for i,v in enumerate(words):
    v=int(v)
    if 0x01000000<=v<0x01100000:
        # 该池槽是否被 pc 相对 LDR 读
        pass
# 有没有代码把某块拷到 0x01000000（找 str/memcpy 目标）—— 粗查：字面量 0x01000000 单独
for t in (0x01000000,0x010026D8,0x01002784,0x010033BC):
    occ=[BASE+int(i)*4 for i in np.nonzero(words==np.uint32(t))[0]]
    print("  0x%08X 字面量出现 %d 处 %s" % (t,len(occ)," ".join("0x%08X"%x for x in occ[:6])))

def src_expr(site):
    for k in range(1,10):
        a=site-4*k
        ins=insn_at(a)
        if ins is None: break
        if ins.op_str.startswith("r0,"):
            return "0x%08X: %s %s" % (a, ins.mnemonic, ins.op_str)
        if ins.mnemonic in ("bl","blx"): break
    return "?"

print("\n===== 助手函数全部调用点 =====")
for h,desc in HELP.items():
    cs=callers_of(h)
    if not cs: continue
    print("\n### 0x%08X  %s   调用点 %d" % (h,desc,len(cs)))
    byfunc=collections.defaultdict(list)
    for c in cs: byfunc[func_start(c) or 0].append(c)
    for f in sorted(byfunc):
        print("  函数 0x%08X : %s" % (f," ".join("0x%08X"%s for s in byfunc[f])))
        for s in byfunc[f][:4]:
            r0=src_expr(s)
            print("      站 0x%08X  r0 <= %s" % (s, r0))

