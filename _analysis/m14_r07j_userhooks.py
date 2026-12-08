
# -*- coding: utf-8 -*-
"""m14_r07j —— 候选「内核 API 派发」站点：折叠前后各跑 1,000,000 条，看谁停了。"""
import os, sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2
from k3ii.host.keypad import KeyPad

IMG=open(os.path.join(HERE,"p0_image.bin"),"rb").read(); BASE=0x02000000; N=len(IMG)
def lit_refs(target):
    out=[]
    for a in range(0x02000000, 0x02000000+N-4, 4):
        if struct.unpack_from("<I", IMG, a-BASE)[0]==target: out.append(a)
    return out

# 候选：表附近被引用的基址 + 引用它们的代码点
CANDS=[0x02153954, 0x02153B1C, 0x02153BFC, 0x02153BE0, 0x02153AA8]
sites={}
for t in CANDS:
    for a in lit_refs(t):
        sites.setdefault(a, []).append(t)
print("候选字面量站点 %d 个：" % len(sites))
for a,ts in sorted(sites.items()):
    print("   0x%08X 引用 %s" % (a, " ".join("0x%08X"%t for t in ts)))

WATCH=sorted(sites)
def measure(cpu, n):
    hits=collections.Counter()
    def hook(uc, address, size, user):
        hits[address]+=1
    hs=[cpu.mu.hook_add(UC_HOOK_CODE, hook, None, a, a) for a in WATCH]
    target=cpu.ins+n; entry=cpu.mu.reg_read(UC_ARM_REG_PC); cpu._stop_reason=""
    try: cpu.run(entry=entry, max_ins=target)
    except Exception as e: print("  运行异常 %r"%(e,))
    for h in hs: cpu.mu.hook_del(h)
    return hits

res={}
for label, collapse in (("折叠前", False), ("折叠后", True)):
    cpu,_=profiles.build("P-resume")
    if collapse:
        kp=KeyPad(cpu); kp.press("KEY91"); kp.collapse(2)
    res[label]=measure(cpu, 1_000_000)
print()
print("%-12s %-12s %s" % ("站点", "折叠前", "折叠后"))
for a in WATCH:
    print("0x%08X   %-12d %d" % (a, res["折叠前"][a], res["折叠后"][a]))
