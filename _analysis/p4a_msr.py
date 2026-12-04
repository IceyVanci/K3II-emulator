
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import *
import struct

def run_case(name, code_words, cpsr_init, regs=None):
    mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    mu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
    mu.mem_map(0x10000, 0x1000)
    mu.mem_write(0x10000, b"".join(struct.pack("<I", w) for w in code_words))
    mu.reg_write(UC_ARM_REG_CPSR, cpsr_init)
    if regs:
        for r, v in regs.items():
            mu.reg_write(r, v)
    try:
        mu.emu_start(0x10000, 0x10000 + 4*len(code_words), 0, 100)
    except Exception as e:
        print("  %s: emu error %s" % (name, e))
    print("  %-34s CPSR %08X -> %08X" % (name, cpsr_init, mu.reg_read(UC_ARM_REG_CPSR)))

def enc_msr_c_imm(imm):
    # msr cpsr_c, #imm  : E321F0?? actually "msr cpsr_c, #0x13" = 0xE321F013
    return 0xE321F000 | (imm & 0xFF)

print("micro-tests of CPSR writes (Cortex-A9 model):")
run_case("msr cpsr_c,#0x13 from 0x1D3", [enc_msr_c_imm(0x13), 0xE1A00000], 0x200001D3)
run_case("msr cpsr_c,#0x13 from 0x1D3 (A9)", [enc_msr_c_imm(0x13), 0xE1A00000], 0x000001D3)
run_case("msr cpsr_c,#0x12 (IRQ mode)", [enc_msr_c_imm(0x12), 0xE1A00000], 0x200001D3)
run_case("msr cpsr_c,#0x1F (sys)", [enc_msr_c_imm(0x1F), 0xE1A00000], 0x200001D3)
# msr cpsr_fsxc, r1 with r1 = 0x20000113 (F cleared, I cleared)
run_case("msr cpsr_fsxc,r1=0x20000113", [0xE12FF001, 0xE1A00000], 0x200001D3, {UC_ARM_REG_R1: 0x20000113})
run_case("msr cpsr_f,r1=0x00000000", [0xE128F001, 0xE1A00000], 0x200001D3, {UC_ARM_REG_R1: 0x00000000})
# mrs r0, apsr
run_case("mrs r0,apsr", [0xE10F0000, 0xE1A00000], 0x20000153)
mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
mu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
mu.mem_map(0x10000, 0x1000)
mu.mem_write(0x10000, struct.pack("<II", 0xE10F0000, 0xE1A00000))
mu.reg_write(UC_ARM_REG_CPSR, 0x20000153)
mu.emu_start(0x10000, 0x10008)
print("  mrs r0,apsr with CPSR=20000153 -> r0=%08X" % mu.reg_read(UC_ARM_REG_R0))
