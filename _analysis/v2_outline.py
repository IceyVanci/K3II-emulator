
# -*- coding: utf-8 -*-
"""V-2：两种运行轮廓下，boot 到底走到哪一步？看控制台输出与停因。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
data = open(IMG, "rb").read()

def uart(cpu):
    for d in cpu.router.devices:
        if hasattr(d, "get_text"):
            return d.get_text()
    return ""

print("== A. 复位、无定时器（= 严格基线配置）==")
cpu = Cpu(data, mode="strict", with_devices=True)
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=4_000_000)
print("   stop=%s ins=%d ticks=%d 取中断=%d" % (cpu._stop_reason, cpu.ins, cpu.timer_ticks, cpu.irqs_taken))
print("   控制台=%r（%d 字符）" % (uart(cpu), len(uart(cpu))))
print()

print("== B. 复位、定时器开、timer_irq=29 ==")
cpu = Cpu(data, mode="strict", with_devices=True)
cpu.timer_enable = True
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=4_000_000)
print("   stop=%s ins=%d ticks=%d 取中断=%d" % (cpu._stop_reason, cpu.ins, cpu.timer_ticks, cpu.irqs_taken))
print("   控制台=%r（%d 字符）" % (uart(cpu), len(uart(cpu))))
print()

print("== C. 复位、定时器开、timer_irq=27 ==")
cpu = Cpu(data, mode="strict", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=4_000_000)
print("   stop=%s ins=%d ticks=%d 取中断=%d" % (cpu._stop_reason, cpu.ins, cpu.timer_ticks, cpu.irqs_taken))
print("   控制台=%r（%d 字符）" % (uart(cpu), len(uart(cpu))))
