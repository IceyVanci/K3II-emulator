
import sys, traceback
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
for irq in (27, 29):
    c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
    c.run(max_ins=20_000_000)
    c.max_ins=10**15
    pcs=[]
    def on(uc,a,s,u):
        if len(pcs)<4000: pcs.append(a)
    h=c.mu.hook_add(unicorn.UC_HOOK_CODE,on)
    c.mu.reg_write(UC_ARM_REG_CPSR, c.mu.reg_read(UC_ARM_REG_CPSR) & ~0x80)
    ok=c.raise_irq(irq)
    start=c.mu.reg_read(UC_ARM_REG_PC)
    err=None
    try:
        c.mu.emu_start(start,0,0,3000)
    except Exception as e:
        err=repr(e)
    c.mu.hook_del(h)
    print("irq %2d ok=%s start=%08X n=%d err=%s" % (irq, ok, start, len(pcs), err))
    print("   first:", " ".join("%08X"%p for p in pcs[:14]))
    print("   last :", " ".join("%08X"%p for p in pcs[-8:]))
    print("   end PC=%08X CPSR=%08X" % (c.mu.reg_read(UC_ARM_REG_PC), c.mu.reg_read(UC_ARM_REG_CPSR)))
