
# -*- coding: utf-8 -*-
"""m20_regwriter2 —— 谁把「真对象」写进注册表？只看**非零**写入与它们的 PC。"""
import os, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
import profiles
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC

LO, HI = 0x40A09008, 0x40A09008 + 120*56
cpu,_=profiles.build("P-cold")
nz=[]
def hook(uc, access, address, size, value, user):
    if value:
        nz.append((address, value, cpu.ins, uc.reg_read(UC_ARM_REG_PC)))
h=cpu.mu.hook_add(UC_HOOK_MEM_WRITE, hook, None, LO, HI)
cpu._stop_reason=""
cpu.run(entry=0x02000200, max_ins=cpu.ins+3_600_000)
cpu.mu.hook_del(h)
print("冷启动 ins=%d；注册表**非零**写入 %d 次" % (cpu.ins, len(nz)))
bypc=collections.Counter(pc for _,_,_,pc in nz)
print("按写入点分组（前 8）：")
for pc,c in bypc.most_common(8):
    print("   pc=0x%08X ×%d" % (pc, c))
print()
print("前 20 条非零写（地址, 值, ins, pc）：")
for a,v,ins,pc in nz[:20]:
    idx=(a-LO)//56+1; off=(a-LO)%56
    print("   0x%08X (第%3d项 +0x%02X) = 0x%08X  ins=%d pc=0x%08X" % (a, idx, off, v, ins, pc))
