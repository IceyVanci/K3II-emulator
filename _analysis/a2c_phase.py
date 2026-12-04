
# -*- coding: utf-8 -*-
"""A-2c：把「tick 唤醒」和「按键中断」分相注入，避免两者抢同一条中断线。

上一版的教训：timer 开着的时候，tick 的 _ic_pending(0x1D) 会把刚注入的 0xB0 覆盖掉，
所以位图一直是 0 —— 看起来像「DSR 不反应」，其实中断根本没送到 DSR。
做法：关掉真定时器，改用引擎的合成 tick（irq_period），先把 tick 走完，
      再注入 0xB0，给它一段独占窗口。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
TCB_TABLE, TCB_STRIDE = 0x409F8008, 0xF0
OBJ128 = 0x40A01808 + 127*0x20
PERIOD = 200_000
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
r32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
r8  = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")
st  = lambda s: r8(TCB_TABLE + s*TCB_STRIDE + 0x3B)
bit128 = lambda: r32(OBJ128 + 0x1C)

cpu.timer_enable = False
cpu.irq_period = PERIOD
cpu.irq_number = cpu.timer_irq
cpu.irq_start = cpu.ins
print("合成 tick: 周期 %d 号 0x%X ; 起始 ins=%d ; 槽77=%d 位图=0x%08X"
      % (PERIOD, cpu.irq_number, cpu.ins, st(77), bit128()))
print()

base_taken = cpu.irqs_taken
for cyc in range(8):
    # 1) 跑到下一个 tick 之后
    target = ((cpu.ins // PERIOD) + 1) * PERIOD + 2
    cpu._stop_reason = ""
    r = cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=target)
    # 2) 注入按键中断，独占 3 万条窗口
    cpu._stop_reason = ""
    cpu.irqs_raised += 1
    cpu._ic_pending(0xB0)
    t_before = cpu.irqs_taken
    r = cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 30_000)
    took = cpu.irqs_taken - t_before
    print("  周期 %d: ins=%9d tick后 槽77=%d 位图=0x%08X | 注入0xB0 取走=%d -> 槽77=%d 位图=0x%08X"
          % (cyc, cpu.ins, st(77), bit128() if cyc == 0 else bit128(), took, st(77), bit128()))
    if st(77) != 2:
        print("  >>> 槽 77 被唤醒，状态 %d" % st(77)); break
print()
print("共取走中断 %d 次（含 tick）" % (cpu.irqs_taken - base_taken))
c = collections.Counter()
for s in range(96):
    try: c[st(s)] += 1
    except Exception: break
print("TCB 状态分布: %s" % dict(c))
