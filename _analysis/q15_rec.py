
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
st = cpu.run(max_ins=8000000)
print("ins", st["instructions"], "taken", st["irq"]["taken"], "ticks", st["timer_ticks"])
def rd(a):
    try: return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
    except Exception: return None
base = 0x409F3008
print("per-IRQ records (0x40 bytes each), handler at +0x0C:")
for n in (27, 29, 30, 0, 5):
    a = base + n * 0x40
    print("   irq %-3d record=0x%08X  +0x00=0x%08X +0x04=0x%08X +0x08=0x%08X +0x0C=0x%08X +0x10=0x%08X +0x1C=0x%08X" % (
        n, a, rd(a), rd(a+4), rd(a+8), rd(a+0xC), rd(a+0x10), rd(a+0x1C)))
# 统计整表里 handler 非 0 的条目
nz = []
for n in range(161):
    a = base + n * 0x40
    v = rd(a + 0xC)
    if v:
        nz.append((n, v))
print("records with handler != 0:", nz[:12], "count", len(nz))
# 找 [r5] 的计数器
import unicorn
from unicorn.arm_const import UC_ARM_REG_R5
print("per-cpu counter (mrc c13,c0,3):")
for a in (0x40308120, 0x40308124, 0x40308128):
    print("   [0x%08X] = %s" % (a, rd(a)))
