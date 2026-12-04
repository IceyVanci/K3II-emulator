
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE, UC_HOOK_MEM_UNMAPPED
from unicorn.arm_const import UC_ARM_REG_PC, UC_CPU_ARM_CORTEX_A9
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000

def build(a9=False, codehook=False, unhook=False, extra=False):
    m = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    if a9: m.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
    m.mem_map(BASE, 0x100F000 & ~0xFFF); m.mem_write(BASE, img)
    m.mem_map(0, 0x1000); m.mem_write(0, img[:0x1000])
    if extra:
        m.mem_map(0xC0000000, 0x10000); m.mem_map(0x40000000, 0x00800000)
    if codehook: m.hook_add(UC_HOOK_CODE, lambda uc,a,s,u: None)
    if unhook: m.hook_add(UC_HOOK_MEM_UNMAPPED, lambda uc,ac,ad,sz,v,u: False)
    return m

for name, kw in [("plain",{}), ("a9",{"a9":True}), ("codehook",{"codehook":True}),
                 ("unhook",{"unhook":True}), ("extra",{"extra":True}),
                 ("a9+codehook",{"a9":True,"codehook":True})]:
    m = build(**kw)
    try:
        m.emu_start(0x00000008, 0, 0, 2)
        print("%-14s OK pc=%08X" % (name, m.reg_read(UC_ARM_REG_PC)))
    except Exception as e:
        print("%-14s FAIL %s pc=%08X" % (name, e, m.reg_read(UC_ARM_REG_PC)))
