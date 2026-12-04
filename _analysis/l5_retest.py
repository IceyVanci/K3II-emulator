
import sys
sys.path.insert(0,".")
from unicorn.arm_const import UC_ARM_REG_CPSR
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
SNAP=S.read("_checkpoints/boot.k3s")
EM=0x409F80F8
print("%-5s %-26s %-10s %-9s %s" % ("irq","stop","EMstate","新任务","未映射次数"))
for irq in (104,105,106,107,143,144,148,194):
    c,_=S.restore(img, SNAP, mode="strict", with_devices=True)
    n0=len(c.journal.records)
    c.mu.reg_write(UC_ARM_REG_CPSR, c.mu.reg_read(UC_ARM_REG_CPSR) & ~0x80)
    c.raise_irq(irq)
    for _ in range(3):
        c.resume(min(c.ins+300_000, 1_140_900_000))
        if c._stop_reason != "max-instructions": break
    bad=[r for r in c.journal.records[n0:] if r.region=="UNMAPPED"]
    em=c.mu.mem_read(EM+0x3B,1)[0]
    print("%-5d %-26s %-10d %-9s %d" % (irq, c._stop_reason, em, "-", len(bad)), flush=True)
    for r in bad[:2]:
        print("        仍在 0x%08X 读 0x%08X" % (r.pc, r.addr))
