
# -*- coding: utf-8 -*-
"""m14_r07_stall —— R07：折叠之后「调度器停摆」的三个观测量（1 轮止损）。"""
import os, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from unicorn import UC_HOOK_CODE
from k3ii.host.keypad import KeyPad

TB,ST=0x409F8008,0xF0
SWITCH=0x0213EE98

def states(mu):
    d=collections.Counter()
    for s in range(96):
        try: d[int.from_bytes(bytes(mu.mem_read(TB+s*ST+0x3B,1)),"little")]+=1
        except Exception: break
    return dict(sorted(d.items()))

def run(cpu, n, extra_hook=None):
    from unicorn.arm_const import UC_ARM_REG_PC
    cnt={"switch":0}
    h=None
    if extra_hook:
        h=cpu.mu.hook_add(UC_HOOK_CODE, extra_hook, None, SWITCH, SWITCH)
    target=cpu.ins+n; entry=cpu.mu.reg_read(UC_ARM_REG_PC); cpu._stop_reason=""
    try:
        cpu.run(entry=entry, max_ins=target)
    except Exception as e:
        print("  运行异常：%r"%(e,))
    if h is not None: cpu.mu.hook_del(h)
    return cnt

def hook(uc, address, size, user):
    pass

for label, do_collapse in (("折叠前", False), ("折叠后", True)):
    cpu,_=profiles.build("P-resume")
    if do_collapse:
        kp=KeyPad(cpu)
        kp.press("KEY91")
        res=kp.collapse(2)
        print("  折叠返回：%r" % (res,))
    ins0=cpu.ins; tk0=cpu.timer_ticks
    hits={"n":0}
    def h(uc, address, size, user): hits["n"]+=1
    run(cpu, 5_000_000, h)
    print("%s：跑 %d 条 → ticks +%d，切换例程命中 %d，TCB 状态 %s"
          % (label, cpu.ins-ins0, cpu.timer_ticks-tk0, hits["n"], states(cpu.mu)))
    from unicorn.arm_const import UC_ARM_REG_PC
    print("        PC=0x%08X stop=%s" % (cpu.mu.reg_read(UC_ARM_REG_PC), cpu._stop_reason or "-"))
    tail=collections.Counter(cpu.tail_pc).most_common(6)
    print("        最近 256 个 PC 的热点：%s" % (" ".join("0x%08X×%d"%(a,c) for a,c in tail),))
    if hits["n"]==0:
        # 停摆后 CPU 在哪儿打转？把最后 8 个 PC 按时间顺序打出来
        print("        最后的 PC 序列（旧→新）：%s" % (" ".join("0x%08X"%a for a in list(cpu.tail_pc)[-10:]),))
