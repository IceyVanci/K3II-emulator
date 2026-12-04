
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()

TICK = 0x02139934

def probe(irq, reach=20_000_000):
    c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
    c.run(max_ins=reach)
    c.max_ins=0
    pcs=[]
    def on(uc,a,s,u):
        if len(pcs)<20000: pcs.append(a)
    h=c.mu.hook_add(unicorn.UC_HOOK_CODE,on)
    c.mu.reg_write(UC_ARM_REG_CPSR, c.mu.reg_read(UC_ARM_REG_CPSR) & ~0x80)
    c.raise_irq(irq)
    start=c.ins
    c.run(entry=c.mu.reg_read(UC_ARM_REG_PC), max_ins=start+3000)
    c.mu.hook_del(h)
    return pcs, c

for irq in (27, 29, 48):
    pcs,c = probe(irq)
    hit = TICK in pcs
    print("irq %2d: 执行 %-5d 条  到达 tick 处理函数 0x%08X ? %s   末尾 PC=%08X stop=%s" % (
        irq, len(pcs), TICK, "是" if hit else "否",
        c.mu.reg_read(UC_ARM_REG_PC), c._stop_reason))
    if pcs:
        print("        前 12 条:", " ".join("%08X"%p for p in pcs[:12]))
