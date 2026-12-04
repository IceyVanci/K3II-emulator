
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_SPSR, UC_ARM_REG_R0, UC_CPU_ARM_CORTEX_A9

m = Uc(UC_ARCH_ARM, UC_MODE_ARM)
m.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
m.mem_map(0x1000, 0x1000)
# msr spsr_fsxc, r0  = E16FF000 | r0  -> 0xE16F0000
m.mem_write(0x1000, bytes.fromhex("00f06fe1") + bytes.fromhex("1eff2fe1"))
m.reg_write(UC_ARM_REG_CPSR, 0xD2)      # IRQ 模式，I=1
m.reg_write(UC_ARM_REG_R0, 0x20000013)  # 目标：SVC 模式
print("before: cpsr=%08X mode=%02X spsr=%08X" % (
    m.reg_read(UC_ARM_REG_CPSR), m.reg_read(UC_ARM_REG_CPSR) & 0x1F, m.reg_read(UC_ARM_REG_SPSR)))
m.emu_start(0x1000, 0, 0, 1)
print("after : cpsr=%08X mode=%02X spsr=%08X" % (
    m.reg_read(UC_ARM_REG_CPSR), m.reg_read(UC_ARM_REG_CPSR) & 0x1F, m.reg_read(UC_ARM_REG_SPSR)))
print()
print("判定：")
print("  正确行为 -> cpsr 仍是 D2（IRQ），spsr 变成 20000013")
print("  有 bug   -> cpsr 被写成 20000013（模式被切到 SVC）")
