import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
g = lambda n: cpu.mu.reg_read(getattr(A, "UC_ARM_REG_"+n))
mem = []
def on_read(uc, access, address, size, value, user):
    mem.append((cpu.ins, address, size, value, g("PC"), g("LR")))
for lo, hi in ((0x30010000, 0x3001FFFF), (0xD0000000, 0xD0FFFFFF)):
    cpu.mu.hook_add(unicorn.UC_HOOK_MEM_READ, on_read, begin=lo, end=hi-1)
st = cpu.run(max_ins=3000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
print("=== all reads in 0x3001xxxx / 0xD0xxxxxx (ins, addr, size, val, pc, lr) ===")
for e in mem:
    print("  ins=%-8d addr=%08X sz=%d val=%08X pc=%08X lr=%08X" % e)
print("total", len(mem))
