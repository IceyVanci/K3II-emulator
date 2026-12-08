
# -*- coding: utf-8 -*-
"""m20_regwriter3 —— 排除「默认桩批量写入」之后，剩下的非零写是谁（真登记？）。"""
import os, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
import profiles
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
LO, HI = 0x40A09008, 0x40A09008 + 120*56
DEFAULT_PC=0x0213534C
cpu,_=profiles.build("P-cold")
rows=[]
def hook(uc, access, address, size, value, user):
    pc=uc.reg_read(UC_ARM_REG_PC)
    if value and pc != DEFAULT_PC:
        rows.append((address, value, cpu.ins, pc))
h=cpu.mu.hook_add(UC_HOOK_MEM_WRITE, hook, None, LO, HI)
cpu._stop_reason=""
cpu.run(entry=0x02000200, max_ins=cpu.ins+3_600_000)
cpu.mu.hook_del(h)
print("排除默认桩写入后，注册表非零写 %d 次" % len(rows))
for a,v,ins,pc in rows[:40]:
    idx=(a-LO)//56+1; off=(a-LO)%56
    print("   第%3d项 +0x%02X = 0x%08X  ins=%d pc=0x%08X" % (idx, off, v, ins, pc))
