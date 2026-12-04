
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
done=[False]
def h(uc, addr, size, user):
    if not done[0]:
        done[0]=True
        uc.reg_write(A.UC_ARM_REG_CPSR, uc.reg_read(A.UC_ARM_REG_CPSR) & ~0x40)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h)
st = cpu.run(max_ins=3000000)
print("ins", st["instructions"], st["stop_reason"], st["pc"])
for r in cpu.journal.records[-3:]:
    print("  #%d %s 0x%08X size=%d pc=0x%08X %s" % (r.seq, r.kind, r.addr, r.size, r.pc, r.reason))
