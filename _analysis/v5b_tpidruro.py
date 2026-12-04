# -*- coding: utf-8 -*-
# V-5b：修正编码后再测 TPIDRURO（mcr/mrc p15,0,rX,c13,c0,4）。
#   正确编码：mcr = 0xEE0D0F90（Rt=0），mrc = 0xEE1D1F90（Rt=1）。
import sys, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_CPSR
CODE = 0x10000
code = [
    0xE3A00000 | (0x1234 & 0xFF) | ((0x1234 >> 8 & 0xF) << 16),  # mov r0,#0x1234 (简化)
    0xEE0D0F90,   # mcr p15,0,r0,c13,c0,4   (写 TPIDRURO = r0)
    0xEE1D1F90,   # mrc p15,0,r1,c13,c0,4   (读 TPIDRURO -> r1)
    0xEAFFFFFE,
]
mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
mu.mem_map(CODE, 0x1000)
mu.mem_write(CODE, b''.join(struct.pack('<I', w) for w in code))
for mode, label in ((0x13, 'SVC'), (0x1F, 'SYS'), (0x10, 'USR')):
    mu.reg_write(UC_ARM_REG_CPSR, mode)
    mu.reg_write(UC_ARM_REG_R0, 0xCAFE0000)
    mu.reg_write(UC_ARM_REG_R1, 0xFFFFFFFF)
    try:
        mu.emu_start(CODE, CODE + (len(code) - 1) * 4, count=10)
        r0 = mu.reg_read(UC_ARM_REG_R0); r1 = mu.reg_read(UC_ARM_REG_R1)
        print('  %s 模式: mov->r0=0x%08X, mrc 读回 r1=0x%08X  %s'
              % (label, r0, r1,
                 'OK（写读一致）' if r1 == r0 else '**不一致**'))
    except Exception as e:
        print('  %s 模式抛异常: %s' % (label, e))
