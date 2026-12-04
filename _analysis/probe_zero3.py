
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
from unicorn.arm_const import UC_ARM_REG_PC
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.max_ins = 1000
mu = cpu.mu
mu.emu_start(0x00000008, 0, 0, 16)
print("exec @0x08 -> pc=%08X" % mu.reg_read(UC_ARM_REG_PC))

# now test a fresh Uc mapping 0 and executing the same bytes
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
m2 = Uc(UC_ARCH_ARM, UC_MODE_ARM)
m2.mem_map(0, 0x1000)
m2.mem_write(0, img[:0x1000])
m2.mem_map(0x02000000, 0x1000)
m2.mem_write(0x02000000, img[:0x1000])
try:
    m2.emu_start(0x00000008, 0, 0, 8)
    print("fresh m2 pc=%08X" % m2.reg_read(UC_ARM_REG_PC))
except Exception as e:
    print("fresh m2 FAIL", e, "pc=%08X" % m2.reg_read(UC_ARM_REG_PC))
