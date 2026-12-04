
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
hot = {}
def hook(uc, addr, size, user):
    if addr in (0x0213B05C, 0x0213B060, 0x0213B064, 0x0213B068):
        regs = {n: uc.reg_read(getattr(A, "UC_ARM_REG_"+n)) for n in ("R0","R1","R2","R3","R4","R5","R6","R7","SP","LR","R8","R9","SL","FP","IP")}
        hot.setdefault(addr, []).append(regs)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=0x0213B05C, end=0x0213B068)
cpu.run(entry=0x02000200, max_ins=120000)
for a in sorted(hot):
    print("=== %08X  hits=%d ===" % (a, len(hot[a])))
    for regs in hot[a][-2:]:
        print("   " + " ".join("%s=%08X" % (k, v) for k, v in regs.items()))
