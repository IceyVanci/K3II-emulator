
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
ev = []
def hook(uc, addr, size, user):
    g = lambda n: uc.reg_read(getattr(A, "UC_ARM_REG_"+n))
    ev.append((cpu.ins, addr, g("R0"), g("R1"), g("LR"), g("SP")))
for a in (0x0252C4D8, 0x0252C4DC):
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=a, end=a)
st = cpu.run(entry=0x02000200, max_ins=800000)
print("ins", st["instructions"], st["stop_reason"])
for e in ev[:10]:
    print("  ins=%d pc=%08X r0=%08X r1=%08X lr=%08X sp=%08X" % e)
print("total", len(ev))
