
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()

def probe(n, reach):
    c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
    c.run(max_ins=reach); c.max_ins=10**15
    log=[]
    def on(uc,a,s,u):
        if len(log)<24:
            log.append((a,uc.reg_read(UC_ARM_REG_R0),uc.reg_read(UC_ARM_REG_PC)))
    c.mu.hook_add(unicorn.UC_HOOK_CODE,on)
    c.mu.reg_write(UC_ARM_REG_CPSR, c.mu.reg_read(UC_ARM_REG_CPSR) & ~0x80)
    c.raise_irq(n)
    try: c.mu.emu_start(c.mu.reg_read(UC_ARM_REG_PC),0,0,600)
    except Exception as e: log.append(("EXC",str(e),0))
    return log

for irq in (48, 64, 27, 29):
    print("=== irq %d reached-dispatch trace (20M) ===" % irq)
    for a,r0,pc in probe(irq, 20_000_000):
        if a=="EXC": print("   EXC",r0); continue
        print("   %08X  r0=%08X" % (a,r0))
