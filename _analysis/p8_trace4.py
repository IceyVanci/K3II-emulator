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
RD = lambda a, n=4: int.from_bytes(bytes(cpu.mu.mem_read(a, n)), "little")

WR = []
def on_write(uc, access, address, size, value, user):
    WR.append((cpu.ins, address, size, value, g("PC"), g("LR")))
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, on_write, begin=0x404B0800, end=0x404B0960)
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, on_write, begin=0x40A10700, end=0x40A10760)
st = cpu.run(max_ins=3000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
print("=== writes into 0x404B0800..0x404B0960 / 0x40A10700..0x40A10760 ===")
for e in WR:
    print("  ins=%-8d addr=%08X sz=%d val=%08X pc=%08X lr=%08X" % e)
print("total writes", len(WR))
print()
print("=== dump 0x404B0800..0x404B0900 (after run) ===")
for a in range(0x404B0800, 0x404B0900, 4):
    print("  %08X = %08X" % (a, RD(a)))
print()
print("=== dump 0x40A10700..0x40A10750 ===")
for a in range(0x40A10700, 0x40A10750, 4):
    print("  %08X = %08X" % (a, RD(a)))
