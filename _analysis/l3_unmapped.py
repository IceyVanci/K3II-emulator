
import sys
sys.path.insert(0,".")
from unicorn.arm_const import UC_ARM_REG_CPSR
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
SNAP=S.read("_checkpoints/boot.k3s")
for irq in (104,105,106,107,143,144,148,194):
    c,_=S.restore(img, SNAP, mode="strict", with_devices=True)
    n0=len(c.journal.records)
    c.mu.reg_write(UC_ARM_REG_CPSR, c.mu.reg_read(UC_ARM_REG_CPSR) & ~0x80)
    c.raise_irq(irq)
    for _ in range(3):
        c.resume(min(c.ins+300_000, 1_140_900_000))
        if c._stop_reason != "max-instructions": break
    bad=[r for r in c.journal.records[n0:] if r.region=="UNMAPPED"]
    print("irq %-3d  停因=%-22s 未映射访问 %d 次" % (irq, c._stop_reason, len(bad)))
    for r in bad[:4]:
        print("        ins=%d pc=0x%08X %s addr=0x%08X size=%d value=0x%X" % (
            r.ins, r.pc, r.kind, r.addr, r.size, r.value))
