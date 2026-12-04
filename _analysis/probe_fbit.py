
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()

def go(clear_f, n=780000):
    cpu = Cpu(img, mode="strict", with_devices=True)
    done = [False]
    def h(uc, addr, size, user):
        if clear_f and not done[0]:
            done[0] = True
            c = uc.reg_read(A.UC_ARM_REG_CPSR)
            uc.reg_write(A.UC_ARM_REG_CPSR, c & ~0x40)   # 清 F
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h)
    st = cpu.run(max_ins=n)
    return st

for tag, cf in (("F=1 (默认)", False), ("F=0 (清掉)", True)):
    st = go(cf)
    print("%-14s ins=%d stop=%s journal=%d console=%d exc=%s"
          % (tag, st["instructions"], st["stop_reason"], st["journal"],
             st["console_chars"], st["exceptions"]["counts"]))
    print("               console: %r" % st["console"][:80])
