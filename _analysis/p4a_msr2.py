
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import *
import struct

def case(name, words, cpsr, regs=None, model=True):
    mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    if model: mu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
    mu.mem_map(0x10000, 0x1000)
    mu.mem_write(0x10000, b"".join(struct.pack("<I", w) for w in words))
    mu.reg_write(UC_ARM_REG_CPSR, cpsr)
    if regs:
        for r, v in regs.items(): mu.reg_write(r, v)
    mu.emu_start(0x10000, 0x10000 + 4*len(words), 0, 100)
    return mu.reg_read(UC_ARM_REG_CPSR)

print("A) msr cpsr_c, #imm  (control field, bits 7:0) -- ARM ARM says F/I/mode all writable")
for imm, label in ((0x13,"SVC F=0 I=0"), (0x53,"SVC F=1 I=0"), (0x93,"SVC F=0 I=1"), (0xD3,"SVC F=1 I=1"), (0x1F,"SYS F=0 I=0"), (0x12,"IRQ F=0 I=0")):
    got = case("", [0xE321F000 | imm, 0xE1A00000], 0x000001D3)
    print("   imm=%02X (%s)  from 0x000001D3 -> %08X   expected %08X" % (imm, label, got, 0x00000100 | imm if (imm & 0x1f)==0x13 else 0))

print()
print("B) direct reg_write(CPSR):")
mu = Uc(UC_ARCH_ARM, UC_MODE_ARM); mu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
mu.mem_map(0x10000,0x1000); mu.mem_write(0x10000, struct.pack("<I",0xE1A00000))
for v in (0x20000113, 0x00000113, 0x20000153):
    mu.reg_write(UC_ARM_REG_CPSR, v)
    print("   write %08X -> read %08X" % (v, mu.reg_read(UC_ARM_REG_CPSR)))

print()
print("C) same with default model (no ctl_set_cpu_model):")
for imm in (0x13, 0x53, 0xD3):
    got = case("", [0xE321F000 | imm, 0xE1A00000], 0x000001D3, model=False)
    print("   imm=%02X -> %08X" % (imm, got))
