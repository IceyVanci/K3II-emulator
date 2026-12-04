
# -*- coding: utf-8 -*-
"""A-2b：打开定时器（真实运行节奏），注入一次 IRQ 0xB0，看等待句柄 128 的任务会不会被唤醒。

为什么之前唤醒不了：上一版把 timer_enable 关掉了，A9 停在 WFI 就没有任何事件能把它叫醒，
调度器根本没机会跑。真实系统里 tick 一直在走。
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
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
r32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
r8  = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")
def st(slot): return r8(TCB_TABLE + slot*TCB_STRIDE + 0x3B)
def bit128(): return r32(OBJ128 + 0x1C)
def dist():
    c = collections.Counter()
    for s in range(96):
        try: c[st(s)] += 1
        except Exception: break
    return dict(c)

print("timer_enable=%s irq_period=%s timer_irq=0x%X 起始 ins=%d"
      % (cpu.timer_enable, cpu.irq_period, getattr(cpu, "timer_irq", -1), cpu.ins))
print("注入前: 槽77=%d 句柄128位图=0x%08X TCB分布=%s" % (st(77), bit128(), dist()))
cpu._stop_reason = ""
cpu.irqs_raised += 1
cpu._ic_pending(0xB0)
taken0 = cpu.irqs_taken
t0 = cpu.ins
marks = []
for k in range(20):
    cpu._stop_reason = ""
    pc = uc.reg_read(UC_ARM_REG_PC)
    r = cpu.run(entry=pc, max_ins=cpu.ins + 100_000)
    marks.append((cpu.ins - t0, r.get("stop_reason"), st(77), bit128(), cpu.irqs_taken - taken0))
    if k % 4 == 0 or st(77) != 2:
        print("  +%8d stop=%-14s 槽77=%d 位图=0x%08X 取走=%d"
              % (marks[-1][0], marks[-1][1], marks[-1][2], marks[-1][3], marks[-1][4]))
    if st(77) != 2:
        print("  >>> 槽 77 状态变了：%d" % st(77))
        break
print()
print("最终 TCB 分布: %s" % dist())
print("槽77 最终=%d ; 句柄128 位图=0x%08X ; 本段共取走中断 %d 次" % (st(77), bit128(), cpu.irqs_taken - taken0))
print("推进指令 %d 条" % (cpu.ins - t0))
