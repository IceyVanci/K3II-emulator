
# -*- coding: utf-8 -*-
"""m14_r07k —— 在切换函数入口抓 LR：谁调用它（间接调用也能抓到返回地址）。"""
import os, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP,
                               UC_ARM_REG_R0, UC_ARM_REG_R4, UC_ARM_REG_CPSR)

SW=0x0213EE24
cpu,_=profiles.build("P-resume")
mu=cpu.mu
rows=collections.Counter()
def hook(uc, address, size, user):
    lr=uc.reg_read(UC_ARM_REG_LR); sp=uc.reg_read(UC_ARM_REG_SP)
    cpsr=uc.reg_read(UC_ARM_REG_CPSR); r0=uc.reg_read(UC_ARM_REG_R0)
    mode=cpsr & 0x1F
    rows[(lr, mode, r0)]+=1
h=mu.hook_add(UC_HOOK_CODE, hook, None, SW, SW)
target=cpu.ins+3_000_000; entry=mu.reg_read(UC_ARM_REG_PC); cpu._stop_reason=""
try: cpu.run(entry=entry, max_ins=target)
except Exception as e: print("异常 %r"%(e,))
mu.hook_del(h)
print("切换函数入口命中 %d 次；不同 (LR, mode, r0) 组合 %d 个：" % (sum(rows.values()), len(rows)))
for (lr,mode,r0),c in rows.most_common(10):
    print("   LR=0x%08X  CPSR模式=0x%02X  r0=0x%08X  ×%d" % (lr,mode,r0,c))
