
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_PC
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
m = Uc(UC_ARCH_ARM, UC_MODE_ARM)
m.mem_map(0, 0x1000); m.mem_write(0, img[:0x1000])
m.mem_map(BASE, 0x100F000 & ~0xFFF); m.mem_write(BASE, img)
print("regions", [(hex(a),hex(b)) for a,b,_ in m.mem_regions()])
for start in (0x00000008, BASE+0x08):
    try:
        m.emu_start(start, 0, 0, 3)
        print("start %08X -> OK pc=%08X" % (start, m.reg_read(UC_ARM_REG_PC)))
    except Exception as e:
        print("start %08X -> FAIL %s pc=%08X" % (start, e, m.reg_read(UC_ARM_REG_PC)))
