
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_WRITE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
pcs = collections.Counter()
seq = []
def on_w(uc, access, address, size, value, user):
    if 0x30080000 <= address < 0x30081000 and (0x54 <= (address & 0xFFF) < 0x56 or (address & 0xFFF) <= 0x0F):
        pc = uc.reg_read(UC_ARM_REG_PC)
        pcs[pc] += 1
        if len(seq) < 6:
            seq.append((c.ins, pc, hex(address), size, value))
c.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
s = c.run(max_ins=20000000)
print("ins=%d console=%d" % (s["instructions"], s["console_chars"]))
print("TX write PCs:", [(hex(k), v) for k, v in pcs.most_common(6)])
print("first:", seq)
