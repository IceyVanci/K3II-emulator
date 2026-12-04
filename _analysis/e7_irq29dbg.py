
import sys
sys.path.insert(0,".")
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
for irq in (27,29):
    c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
    c.run(max_ins=20_000_000)
    c.max_ins=0
    c.mu.reg_write(UC_ARM_REG_CPSR, c.mu.reg_read(UC_ARM_REG_CPSR) & ~0x80)
    ok=c.raise_irq(irq)
    pc=c.mu.reg_read(UC_ARM_REG_PC); cpsr=c.mu.reg_read(UC_ARM_REG_CPSR)
    print("irq %2d raise=%s PC=%08X CPSR=%08X mode=%02X I=%d pending=%s due=%s irq_due=%s" % (
        irq, ok, pc, cpsr, cpsr&0x1F, (cpsr>>7)&1,
        c._pending_irq, c._due_irq, c._irq_due))
    c._stop_reason=""
    try:
        c.mu.emu_start(pc,0,0,0)
        print("     emu_start 正常返回, PC=%08X ins=%d" % (c.mu.reg_read(UC_ARM_REG_PC), c.ins))
    except Exception as e:
        print("     emu_start 异常: %r" % (e,))
