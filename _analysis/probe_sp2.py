
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
rec = []
def hook(uc, addr, size, user):
    g = lambda n: uc.reg_read(getattr(A, "UC_ARM_REG_"+n))
    rec.append((addr, {k: g(k) for k in ("R0","R1","R2","R4","R5","R7","SB","SL","SP","LR")}))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=0x0213BB10, end=0x0213BB44)
cpu.run(entry=0x02000200, max_ins=800000)
for a, regs in rec[-6:]:
    print("%08X " % a + " ".join("%s=%08X" % (k, v) for k, v in regs.items()))
print("total hits", len(rec))
