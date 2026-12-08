
# -*- coding: utf-8 -*-
"""m20_regwriter —— P1：服务注册表（0x40A09008 起 120 项）在冷启动期间被谁写过？

判据：若冷启动全程对这张表**零写入**，说明那 4 个真登记不是运行时注册的（而是预置数据），
      也就意味着「116 个空槽」不是「没人来登记」，而是「这批槽本来就要靠别的核填」。
"""
import os, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
import profiles
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC

LO, HI = 0x40A09008, 0x40A09008 + 120*56
cpu,_=profiles.build("P-cold")     # 冷启动到冻结基线
hits=collections.Counter(); first={}
def hook(uc, access, address, size, value, user):
    hits[address]+=1
    if address not in first: first[address]=(cpu.ins, view(cpu))
def view(c):
    try:
        return c.mu.reg_read(UC_ARM_REG_PC)
    except Exception:
        return None
h=cpu.mu.hook_add(UC_HOOK_MEM_WRITE, hook, None, LO, HI)
cpu._stop_reason=""
cpu.run(entry=0x02000200, max_ins=cpu.ins+3_600_000)
cpu.mu.hook_del(h)
print("冷启动跑到 ins=%d（stop=%s）" % (cpu.ins, cpu._stop_reason))
print("对注册表 [0x%08X,0x%08X) 的写入：%d 次，涉及 %d 个字节地址" % (LO, HI, sum(hits.values()), len(hits)))
if hits:
    for addr,c in hits.most_common(10):
        ins,pc=first[addr]
        print("   0x%08X ×%-3d 首次 ins=%d pc=0x%08X" % (addr, c, ins, pc or 0))
else:
    print("   ⇒ 冷启动全程零写入：那 4 个真登记不是运行时注册的（是镜像/检查点里的预置数据）")
