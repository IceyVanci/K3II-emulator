# -*- coding: utf-8 -*-
import sys, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR
CODE, STACK = 0x10000, 0x20000
code = [0xE321F0D2, 0xE8DD4000, 0xE321F0DF, 0xEAFFFFFE]
for start_mode, label in ((0x1F, 'SYS'), (0x12, 'IRQ')):
    mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    mu.mem_map(CODE, 0x1000); mu.mem_map(STACK, 0x1000)
    mu.mem_write(CODE, b''.join(struct.pack('<I', w) for w in code))
    mu.mem_write(STACK, struct.pack('<II', 0x2222, 0))
    # 先把 IRQ 和 SYS 两个 bank 的 SP 都设好，避免切模式后 SP=0
    mu.reg_write(UC_ARM_REG_CPSR, 0x12 | 0xC0); mu.reg_write(UC_ARM_REG_SP, STACK)
    mu.reg_write(UC_ARM_REG_CPSR, 0x1F | 0xC0); mu.reg_write(UC_ARM_REG_SP, STACK)
    mu.reg_write(UC_ARM_REG_CPSR, start_mode | 0xC0)
    mu.reg_write(UC_ARM_REG_LR, 0xAAAA)
    mu.emu_start(CODE, CODE + (len(code) - 1) * 4, count=12)
    got = mu.reg_read(UC_ARM_REG_LR)
    print('   从 %s 起步：栈上 0x2222 -> 结束(SYS) LR = 0x%08X  %s'
          % (label, got, 'OK（^ 生效）' if got == 0x2222 else '**^ 没生效**'))
