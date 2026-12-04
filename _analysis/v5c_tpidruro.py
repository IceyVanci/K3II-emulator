# -*- coding: utf-8 -*-
import sys, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_CPSR
CODE = 0x10000
code = [0xEE0D0F90, 0xEE1D1F90, 0xEAFFFFFE]
mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
mu.mem_map(CODE, 0x1000)
mu.mem_write(CODE, b''.join(struct.pack('<I', w) for w in code))
for mode, label in ((0x13, 'SVC'), (0x1F, 'SYS'), (0x10, 'USR')):
    mu.reg_write(UC_ARM_REG_CPSR, mode)
    mu.reg_write(UC_ARM_REG_R0, 0xCAFE0000)
    mu.reg_write(UC_ARM_REG_R1, 0xFFFFFFFF)
    try:
        mu.emu_start(CODE, CODE + 8, count=6)
        r0 = mu.reg_read(UC_ARM_REG_R0); r1 = mu.reg_read(UC_ARM_REG_R1)
        print('  %s: write r0=0x%08X -> mrc read back r1=0x%08X  %s'
              % (label, r0, r1, 'OK' if (r1 & 0xFFFFFFFF) == r0 else 'MISMATCH'))
    except Exception as e:
        print('  %s raised: %s' % (label, e))
