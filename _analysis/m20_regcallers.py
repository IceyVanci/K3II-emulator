
# -*- coding: utf-8 -*-
"""m20_regcallers —— 谁调用注册 API 0x02135628？（冷启动，记录 LR 与参数）"""
import os, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
import profiles
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC
REG=0x02135628
cpu,_=profiles.build("P-cold")
rows=[]
def hook(uc, address, size, user):
    rows.append((cpu.ins, uc.reg_read(UC_ARM_REG_LR), uc.reg_read(UC_ARM_REG_R0),
                 uc.reg_read(UC_ARM_REG_R1)))
h=cpu.mu.hook_add(UC_HOOK_CODE, hook, None, REG, REG)
cpu._stop_reason=""
cpu.run(entry=0x02000200, max_ins=cpu.ins+3_600_000)
cpu.mu.hook_del(h)
print("注册 API 0x%08X 在冷启动里被调用 %d 次：" % (REG, len(rows)))
for ins,lr,r0,r1 in rows:
    print("   ins=%7d LR=0x%08X index=%d desc=0x%08X" % (ins, lr, r0, r1))
