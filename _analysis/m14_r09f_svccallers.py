
# -*- coding: utf-8 -*-
"""m14_r09f —— svc #6 包装 0x02544CB8 的调用者（LR）分布：折叠前后谁在调内核。"""
import os, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_PC
from k3ii.host.keypad import KeyPad

SVC_WRAP=0x02544CB8
def measure(cpu, n):
    per=collections.Counter()
    def hook(uc, address, size, user):
        per[(uc.reg_read(UC_ARM_REG_LR), uc.reg_read(UC_ARM_REG_R0)&0xFFFFFFFF)]+=1
    h=cpu.mu.hook_add(UC_HOOK_CODE, hook, None, SVC_WRAP, SVC_WRAP)
    target=cpu.ins+n; entry=cpu.mu.reg_read(UC_ARM_REG_PC); cpu._stop_reason=""
    try: cpu.run(entry=entry, max_ins=target)
    except Exception as e: print("  异常 %r"%(e,))
    cpu.mu.hook_del(h)
    return per

res={}
for label, collapse in (("折叠前", False), ("折叠后", True)):
    cpu,_=profiles.build("P-resume")
    if collapse:
        kp=KeyPad(cpu); kp.press("KEY91"); kp.collapse(2)
    res[label]=measure(cpu, 2_000_000)
    print("%s：svc #6 共 %d 次，调用点 %d 个" % (label, sum(res[label].values()), len({k[0] for k in res[label]})))
    for (lr,r0),c in res[label].most_common(8):
        print("    调用点 LR=0x%08X  r0=0x%08X  ×%d" % (lr,r0,c))
print()
print("折叠后消失的调用点：", sorted({k[0] for k in res["折叠前"]} - {k[0] for k in res["折叠后"]}))
print("折叠后新增的调用点：", sorted({k[0] for k in res["折叠后"]} - {k[0] for k in res["折叠前"]}))
