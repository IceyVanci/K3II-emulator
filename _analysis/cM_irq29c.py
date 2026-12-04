
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
c.run(max_ins=20_000_000)
c.max_ins=10**15
pcs=[]
def on(uc,a,s,u):
    if len(pcs)<4000: pcs.append(a)
h=c.mu.hook_add(unicorn.UC_HOOK_CODE,on)
c.mu.reg_write(UC_ARM_REG_CPSR, c.mu.reg_read(UC_ARM_REG_CPSR) & ~0x80)
print("raise 29 ->", c.raise_irq(29), "PC=%08X" % c.mu.reg_read(UC_ARM_REG_PC))
pc=c.mu.reg_read(UC_ARM_REG_PC)
for k in range(3000):
    try:
        c.mu.emu_start(pc,0,0,1)
    except Exception as e:
        print("stop at k=%d : %r" % (k,e)); break
    npc=c.mu.reg_read(UC_ARM_REG_PC)
    if npc==pc: break
    pc=npc
c.mu.hook_del(h)
print("n=%d" % len(pcs))
print("first:", " ".join("%08X"%p for p in pcs[:16]))
print("last :", " ".join("%08X"%p for p in pcs[-10:]))
