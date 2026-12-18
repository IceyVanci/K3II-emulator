from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
for i in range(3):
    u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    u.mem_map(0x02000000, 0x1000)
