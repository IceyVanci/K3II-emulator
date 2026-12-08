
# -*- coding: utf-8 -*-
"""m14_r09d —— 在 INTR 里读 PC 找出 SVC 立即数（折叠前后各 2,000,000 条）。"""
import os, sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from unicorn import UC_HOOK_INTR
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR
from k3ii.host.keypad import KeyPad

IMG=open(os.path.join(HERE,"p0_image.bin"),"rb").read(); BASE=0x02000000
def word(a):
    off=a-BASE
    if not (0<=off<len(IMG)-4): return None
    return struct.unpack_from("<I", IMG, off)[0]

def measure(cpu, n):
    per=collections.Counter(); where=collections.Counter()
    def hook(uc, intno, user):
        if intno!=2: return
        pc=uc.reg_read(UC_ARM_REG_PC); lr=uc.reg_read(UC_ARM_REG_LR)
        found=None
        for base,name in ((pc,"pc"), (lr,"lr"), (lr-4,"lr-4"), (pc-4,"pc-4")):
            w=word(base)
            if w is not None and (w & 0x0F000000)==0x0F000000:
                found=(w & 0xFFFFFF, name, base); break
        if found:
            per[found[0]]+=1; where[(found[1],found[2])]+=1
        else:
            per[-1]+=1; where[("?",pc)]+=1
    h=cpu.mu.hook_add(UC_HOOK_INTR, hook)
    target=cpu.ins+n; entry=cpu.mu.reg_read(UC_ARM_REG_PC); cpu._stop_reason=""
    try: cpu.run(entry=entry, max_ins=target)
    except Exception as e: print("  异常 %r"%(e,))
    cpu.mu.hook_del(h)
    return per, where

res={}
for label, collapse in (("折叠前", False), ("折叠后", True)):
    cpu,_=profiles.build("P-resume")
    if collapse:
        kp=KeyPad(cpu); kp.press("KEY91"); kp.collapse(2)
    per,where=measure(cpu, 2_000_000)
    res[label]=per
    print("%s：svc 号 %s（合计 %d）；svc 指令站点 %s"
          % (label, per.most_common(8), sum(per.values()),
             [(k, v) for k, v in where.most_common(5)]))
print()
for k in sorted(set(res["折叠前"]) | set(res["折叠后"])):
    b,a=res["折叠前"][k], res["折叠后"][k]
    print("svc #%-4d 折叠前 %-4d 折叠后 %-4d%s" % (k,b,a,
          "   <== 折叠后消失" if b and not a else ("   <== 新增" if a and not b else "")))
