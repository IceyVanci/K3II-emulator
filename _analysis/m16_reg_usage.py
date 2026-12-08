
# -*- coding: utf-8 -*-
"""m16_reg_usage —— 注册表里的处理函数/回调在稳态里被执行过没有。"""
import os, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC

WATCH={
    0x02136330: "服务分派器",
    0x02135284: "默认桩处理函数",
    0x02134DD4: "唯一真处理函数",
    0x0214015C: "#8 回调1", 0x021456A0: "#8 回调2", 0x02145834: "#8 回调3", 0x021458B4: "#8 回调4",
    0x0214146C: "#9 回调", 0x0213B1A8: "#17 回调",
    0x02143704: "#40 回调1", 0x02143788: "#40 回调2", 0x02143874: "#40 回调3",
}
cpu,_=profiles.build("P-resume")
hits=collections.Counter()
def mk(a):
    def cb(uc, address, size, user): hits[a]+=1
    return cb
hs=[cpu.mu.hook_add(UC_HOOK_CODE, mk(a), None, a, a) for a in WATCH]
target=cpu.ins+2_000_000; entry=cpu.mu.reg_read(UC_ARM_REG_PC); cpu._stop_reason=""
try: cpu.run(entry=entry, max_ins=target)
except Exception as e: print("异常 %r"%(e,))
for h in hs: cpu.mu.hook_del(h)
print("窗口 %d 条指令内的命中：" % (2_000_000,))
for a,name in WATCH.items():
    print("   0x%08X %-16s %d" % (a, name, hits[a]))
