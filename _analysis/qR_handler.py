
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
hits = []
def on_code(uc, address, size, user):
    if address == 0x022EC2B8:      # bxne lr -> 处理器入口
        hits.append((cpu.ins, uc.reg_read(UC_ARM_REG_LR),
                     uc.reg_read(UC_ARM_REG_R3), uc.reg_read(UC_ARM_REG_IP)))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=20000000)
print("irq taken", st["irq"]["taken"], "dispatch sites hit", len(hits))
for h in hits[:12]:
    print("   ins=%-9d handler=0x%08X  r3=0x%08X ip=0x%08X" % h)
from collections import Counter
print("handlers:", Counter(h[1] for h in hits).most_common(8))
