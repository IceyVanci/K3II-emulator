
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
for irq in (27, 29, 48):
    c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
    c.run(max_ins=20_000_000)
    c.max_ins=10**15
    pc0=c.mu.reg_read(UC_ARM_REG_PC)
    cpsr0=c.mu.reg_read(UC_ARM_REG_CPSR)
    print("irq %2d  before: PC=%08X CPSR=%08X I=%d mode=%d ins=%d stop=%s" % (
        irq, pc0, cpsr0, (cpsr0>>7)&1, cpsr0&0x1F, c.ins, c._stop_reason))
    print("        timer_irq=%d timer_enable=%s pending=%s" % (
        c.timer_irq, c.timer_enable, c._pending_irq))
    clk = c.router.find(0xF8100000)
    try:
        st = clk.word(0x10C); en = clk.word(0x1100)
        print("        IC status(0x10C)=%08X  0x1100=%08X" % (st, en))
    except Exception as e:
        print("        clk read err", e)
    if hasattr(c, "exc"):
        print("        line_enabled(%d)=%s" % (irq, c.exc.line_enabled(irq) if hasattr(c.exc,'line_enabled') else "?"))
    c.mu.reg_write(UC_ARM_REG_CPSR, cpsr0 & ~0x80)
    ok = c.raise_irq(irq)
    print("        raise_irq -> %s ; PC now %08X ; irqs_taken=%d" % (
        ok, c.mu.reg_read(UC_ARM_REG_PC), c.irqs_taken))
    print()
