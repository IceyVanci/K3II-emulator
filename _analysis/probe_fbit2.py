
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()

def go(clear_mask, n=780000):
    cpu = Cpu(img, mode="strict", with_devices=True)
    done=[False]; hits={}
    def clr(uc, addr, size, user):
        if not done[0]:
            done[0]=True
            c = uc.reg_read(A.UC_ARM_REG_CPSR)
            uc.reg_write(A.UC_ARM_REG_CPSR, c & ~clear_mask)
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, clr)
    def h(uc, addr, size, user):
        hits[addr] = hits.get(addr,0)+1
    for a in (0x0212E9C4, 0x0212E9D0, 0x02300404, 0x0252C4DC):
        cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=a, end=a)
    st = cpu.run(max_ins=n)
    return st, hits

for tag, m in (("nothing",0), ("clear F (0x40)",0x40), ("clear I (0x80)",0x80), ("clear A (0x100)",0x100)):
    st, h = go(m)
    print("%-15s ins=%d journal=%d console=%d exc=%s" % (tag, st["instructions"], st["journal"], st["console_chars"], st["exceptions"]["counts"]))
    print("                hits:", {"0x%08X"%k:v for k,v in sorted(h.items())})
