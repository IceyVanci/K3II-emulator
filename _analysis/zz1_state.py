
import sys, time
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_WRITE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
ADDR = 0x409F8008 + 0x3B
log = []
stop = {"v": False}
def on_w(uc, access, address, size, value, user):
    if ADDR <= address < ADDR + 4:
        log.append((c.ins, address, value, size, uc.reg_read(UC_ARM_REG_PC)))
        if len(log) <= 40 and value == 8:
            stop["v"] = True
            uc.emu_stop()
c.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
t0 = time.time()
s = c.run(max_ins=6_000_000_000)
print("elapsed %.1fs ins=%d stop=%s  writes to INIT state byte: %d" % (
    time.time()-t0, s["instructions"], s["stop_reason"], len(log)))
for x in log[:30]:
    print("   ins=%-12d [0x%08X] <- 0x%02X (size %d) pc=0x%08X" % x)
