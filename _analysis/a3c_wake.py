
# -*- coding: utf-8 -*-
"""A-3c：连续注入 0xB0，看 TCB 槽 77 会不会被唤醒（这次正确清停因）。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
TCB_TABLE, TCB_STRIDE = 0x409F8008, 0xF0
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
r32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
r8  = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")
SLOT = 77
def st77(): return r8(TCB_TABLE + SLOT*TCB_STRIDE + 0x3B)
def obj128(): return r32(0x40A01808 + 127*0x20 + 0x1C)

cpu.irq_period = 0; cpu.timer_enable = False; cpu._pending_irq = None; cpu._irq_due = False
print("注入前: 槽77 状态=%d 句柄128 位图=0x%08X ins=%d" % (st77(), obj128(), cpu.ins))
for i in range(5):
    cpu._stop_reason = ""
    cpu.irqs_raised += 1
    cpu._ic_pending(0xB0)
    pc = uc.reg_read(UC_ARM_REG_PC)
    r = cpu.run(entry=pc, max_ins=cpu.ins + 150_000)
    print("  第%d次: stop=%-14s ins=%d 取走=%d 槽77=%d 位图=0x%08X pc=0x%08X"
          % (i+1, r.get("stop_reason"), cpu.ins, cpu.irqs_taken, st77(), obj128(),
             uc.reg_read(UC_ARM_REG_PC)))
print()
print("再给 100 万条让被唤醒的任务跑起来:")
cpu._stop_reason = ""
before = cpu.ins
r = cpu.run(max_ins=cpu.ins + 1_000_000)
print("  stop=%s 前进=%d 槽77=%d 位图=0x%08X" % (r.get("stop_reason"), cpu.ins-before, st77(), obj128()))
# 全槽状态分布
from collections import Counter
cnt = Counter()
for s in range(96):
    try: cnt[r8(TCB_TABLE+s*TCB_STRIDE+0x3B)] += 1
    except Exception: break
print("  TCB 状态分布: %s" % dict(cnt))
