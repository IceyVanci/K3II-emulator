
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
print("image bytes @0x44:", img[0x44:0x60].hex())
for irq in (27,29):
    c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
    c.run(max_ins=20_000_000)
    c.max_ins=10**15
    c.mu.reg_write(UC_ARM_REG_CPSR, c.mu.reg_read(UC_ARM_REG_CPSR) & ~0x80)
    ok=c.raise_irq(irq)
    pc=c.mu.reg_read(UC_ARM_REG_PC); cpsr=c.mu.reg_read(UC_ARM_REG_CPSR)
    try:
        b=c.mu.mem_read(pc,4)
        ins=int.from_bytes(b,"little")
    except Exception as e:
        ins=None; print("   mem_read err", e)
    print("irq %2d ok=%s PC=%08X CPSR=%08X mode=%02X I=%d T=%d   word@PC=%s" % (
        irq, ok, pc, cpsr, cpsr&0x1F, (cpsr>>7)&1, (cpsr>>5)&1,
        ("%08X"%ins) if ins is not None else "----"))
    n=0
    for k in range(5):
        try:
            c.mu.emu_start(pc,0,0,1)
        except Exception as e:
            print("      step %d exc %r" % (k,e)); break
        npc=c.mu.reg_read(UC_ARM_REG_PC)
        print("      step %d: %08X -> %08X" % (k,pc,npc))
        if npc==pc: break
        pc=npc
    print()
