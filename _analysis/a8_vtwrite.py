
import sys, time
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_HOOK_MEM_WRITE, UC_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
LO, HI = 0x021534C4, 0x02153520
hits = []
def on_w(uc, access, address, size, value, user):
    if address < HI and address + size > LO:
        hits.append((c.ins, address, size, value, uc.reg_read(UC_ARM_REG_PC)))
c.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
t0 = time.time()
s = c.run(max_ins=1_140_000_000)
print("elapsed %.1fs ins=%d  writes into the IC vtable 0x021534C4..0x02153520: %d" % (
    time.time()-t0, s["instructions"], len(hits)))
for x in hits[:20]:
    print("   ins=%-12d addr=0x%08X size=%d val=0x%08X pc=0x%08X" % x)
