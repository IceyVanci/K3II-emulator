
# -*- coding: utf-8 -*-
"""V-1：核对审计意见的第一条 —— IRQ 27 与 IRQ 29 到底哪条线才真的会投递？

直接看三件事：
  1) 固件写进 0xF8101100 的使能位是哪几位（irq_enable_bits）
  2) line_enabled(27) / line_enabled(29) 各是什么
  3) 分别用 timer_irq=27 / 29 从复位跑 800 万条，timer_ticks 与 TCB 状态分布
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
TB, ST = 0x409F8008, 0xF0
data = open(IMG, "rb").read()

def dist(cpu):
    r8 = lambda a: int.from_bytes(bytes(cpu.mu.mem_read(a,1)),"little")
    c = collections.Counter()
    for s in range(96):
        try: c[r8(TB+s*ST+0x3B)] += 1
        except Exception: break
    return dict(c)

def run(label, timer_irq, budget, from_reset=True):
    img = data if from_reset else None
    if from_reset:
        cpu = S.restore(data, None, mode="strict", with_devices=True)[0] if False else None
        from k3ii.engine.cpu import Cpu
        cpu = Cpu(data, mode="strict", with_devices=True)
        pc0 = 0x02000200
    else:
        cpu, _ = S.restore(data, S.read(SNAP), mode="strict", with_devices=True)
        pc0 = cpu.mu.reg_read(UC_ARM_REG_PC)
    cpu.timer_enable = True
    cpu.timer_irq = timer_irq
    cpu.irq_period = 0
    bits = getattr(cpu.timer, "irq_enable_bits", None)
    cpu._stop_reason = ""
    cpu.run(entry=pc0, max_ins=budget)
    bits2 = getattr(cpu.timer, "irq_enable_bits", None)
    print("%-28s timer_irq=%2d 预算=%9d" % (label, timer_irq, budget))
    print("    使能位（跑前）=%s  跑后=0x%08X" % (("0x%08X" % bits) if bits is not None else "无", bits2 or 0))
    try:
        print("    line_enabled(27)=%s line_enabled(29)=%s"
              % (cpu.timer.line_enabled(27), cpu.timer.line_enabled(29)))
    except Exception as e:
        print("    line_enabled 不可用:", e)
    print("    timer_ticks=%d irqs_raised=%d irqs_taken=%d" %
          (cpu.timer_ticks, cpu.irqs_raised, cpu.irqs_taken))
    print("    stop=%-18s PC=0x%08X  指令=%d" % (cpu._stop_reason, cpu.mu.reg_read(UC_ARM_REG_PC), cpu.ins))
    print("    TCB 分布=%s" % dist(cpu))
    print()

print("== A. 从复位，timer_irq=27 ==")
run("复位+IRQ27", 27, 8_000_000)
print("== B. 从复位，timer_irq=29 ==")
run("复位+IRQ29", 29, 8_000_000)
print("== C. 从检查点，timer_irq=29 ==")
run("检查点+IRQ29", 29, 8_000_000, from_reset=False)
