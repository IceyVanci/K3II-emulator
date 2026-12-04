
# -*- coding: utf-8 -*-
"""V-4：决定性实验 —— 从复位、定时器开，跑到 ins≈1.2B（WFI 快进计入），
看 87 个 dormant 的任务会不会变成 waiting（= 它们曾被启动过）。

如果变成了 waiting：说明调度器是工作的，只是需要大量 tick 才推进；
我此前「没有任何任务被调度」的结论就必须修正。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
data = open(IMG, "rb").read()
TB, ST = 0x409F8008, 0xF0
r8  = lambda cpu,a: int.from_bytes(bytes(cpu.mu.mem_read(a,1)),"little")

def dist(cpu):
    c = collections.Counter()
    for s in range(96):
        try: c[r8(cpu, TB+s*ST+0x3B)] += 1
        except Exception: break
    return dict(c)

# 先看检查点自身（不跑）的分布，确认 ins 计数
cpu0, _ = S.restore(data, S.read(SNAP), mode="strict", with_devices=True)
print("检查点原样: ins=%d ticks=%d wfi=%s 分布=%s"
      % (cpu0.ins, cpu0.timer_ticks, getattr(cpu0, "wfi_count", "?"), dist(cpu0)))
print()

cpu = Cpu(data, mode="strict", with_devices=True)
cpu.timer_enable = True
cpu._stop_reason = ""
target = 1_250_000_000
last = 0
cpu.run(entry=0x02000200, max_ins=target)
print("从复位跑到 ins=%d（stop=%s）ticks=%d 取中断=%d" % (cpu.ins, cpu._stop_reason, cpu.timer_ticks, cpu.irqs_taken))
print("   最终分布=%s" % dist(cpu))
