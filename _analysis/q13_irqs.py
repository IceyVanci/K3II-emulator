
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
def run_with(irq):
    cpu = Cpu(img, mode="strict", with_devices=True)
    cpu.timer_enable = True
    cpu.timer_irq = irq
    hits = []
    def on_code(uc, address, size, user):
        if address == 0x025CD660:
            hits.append((cpu.ins, uc.reg_read(UC_ARM_REG_R1), uc.reg_read(UC_ARM_REG_R0)))
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
    st = cpu.run(max_ins=6000000)
    return st, hits

for irq in (27, 29, 30):
    st, hits = run_with(irq)
    cnt = collections.Counter(h[1] for h in hits)
    print("irq %-3d taken=%-4d handlers=%s" % (irq, st["irq"]["taken"],
          [(hex(k), v) for k, v in cnt.most_common(4)]))
    if hits:
        print("        first ins=%d handler=0x%08X r0=0x%08X" % hits[0])
