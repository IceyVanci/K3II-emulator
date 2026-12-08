
# -*- coding: utf-8 -*-
"""m14_r09b —— 用 UC_HOOK_INTR 数 SVC（比按站点挂钩子便宜得多）：折叠前后各跑 2,000,000 条。"""
import os, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from unicorn import UC_HOOK_INTR
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.host.keypad import KeyPad

def measure(cpu, n):
    intr=collections.Counter()
    def hook(uc, intno, user):
        intr[intno]+=1
    h=cpu.mu.hook_add(UC_HOOK_INTR, hook)
    target=cpu.ins+n; entry=cpu.mu.reg_read(UC_ARM_REG_PC); cpu._stop_reason=""
    try: cpu.run(entry=entry, max_ins=target)
    except Exception as e: print("  异常 %r"%(e,))
    cpu.mu.hook_del(h)
    return intr

for label, collapse in (("折叠前", False), ("折叠后", True)):
    cpu,_=profiles.build("P-resume")
    if collapse:
        kp=KeyPad(cpu); kp.press("KEY91"); kp.collapse(2)
    intr=measure(cpu, 2_000_000)
    print("%s：INTR 事件 %d 次，分布 %s" % (label, sum(intr.values()), dict(sorted(intr.items()))))
