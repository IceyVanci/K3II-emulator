
# -*- coding: utf-8 -*-
"""m16_svc_actual —— SVC 链里哪几段**真的**在模拟器里跑：验证「引擎接管 SVC」这个怀疑。"""
import os, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from unicorn import UC_HOOK_CODE, UC_HOOK_INTR
from unicorn.arm_const import UC_ARM_REG_PC

WATCH={0x022EC204:"SVC 异常向量处理", 0x022EC2A8:"查表分派", 0x02151EC0:"svc#6 处理函数",
       0x02151EF0:"其内部主体", 0x02151F28:"r1<=0 分支", 0x02136330:"服务分派器",
       0x0213EE24:"调度切换函数", 0x02544CB4:"syscall 包装入口"}
cpu,_=profiles.build("P-resume")
hits=collections.Counter(); intr=collections.Counter()
def mk(a):
    def cb(uc, address, size, user): hits[a]+=1
    return cb
hs=[cpu.mu.hook_add(UC_HOOK_CODE, mk(a), None, a, a) for a in WATCH]
def ih(uc, intno, user): intr[intno]+=1
hi=cpu.mu.hook_add(UC_HOOK_INTR, ih)
target=cpu.ins+2_000_000; entry=cpu.mu.reg_read(UC_ARM_REG_PC); cpu._stop_reason=""
try: cpu.run(entry=entry, max_ins=target)
except Exception as e: print("异常 %r"%(e,))
for h in hs: cpu.mu.hook_del(h)
cpu.mu.hook_del(hi)
print("窗口 2,000,000 条；INTR 事件 %s" % dict(intr))
for a,name in WATCH.items():
    print("   0x%08X %-14s %d" % (a, name, hits[a]))
