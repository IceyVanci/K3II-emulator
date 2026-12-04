
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_CPU_ARM_CORTEX_A9, UC_CPU_ARM_CORTEX_A15, UC_CPU_ARM_CORTEX_A8, UC_CPU_ARM_CORTEX_A7

def trial(model, name):
    m = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    try:
        m.ctl_set_cpu_model(model)
    except Exception as e:
        print("%-12s model-set failed: %s" % (name, e)); return
    m.mem_map(0x1000, 0x1000)
    # msr cpsr_c, #0x13 ; bx lr
    m.mem_write(0x1000, bytes.fromhex("03f021e3") + bytes.fromhex("1eff2fe1"))
    m.reg_write(UC_ARM_REG_CPSR, 0x1D3)      # SVC, I=1, F=1, A=1
    before = m.reg_read(UC_ARM_REG_CPSR)
    m.emu_start(0x1000, 0, 0, 1)
    after = m.reg_read(UC_ARM_REG_CPSR)
    print("%-12s before=%08X after=%08X  I=%d F=%d  %s"
          % (name, before, after, (after>>7)&1, (after>>6)&1,
             "OK(清掉了)" if not (after & 0xC0) else "BUG(F/I 没清)"))

trial(UC_CPU_ARM_CORTEX_A9, "A9")
trial(UC_CPU_ARM_CORTEX_A8, "A8")
trial(UC_CPU_ARM_CORTEX_A15, "A15")
trial(UC_CPU_ARM_CORTEX_A7, "A7")
