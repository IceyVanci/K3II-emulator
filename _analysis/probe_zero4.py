
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_PC
img = open("_analysis/p0_image.bin","rb").read()
for base in (0x0, 0x1000, 0x2000):
    m = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    m.mem_map(base, 0x1000)
    m.mem_write(base, img[:0x1000])
    m.mem_map(0x02000000, 0x1000)
    m.mem_write(0x02000000, img[:0x1000])
    try:
        m.emu_start(base + 0x08, 0, 0, 4)
        print("base %06X -> OK pc=%08X" % (base, m.reg_read(UC_ARM_REG_PC)))
    except Exception as e:
        print("base %06X -> FAIL %s" % (base, e))
