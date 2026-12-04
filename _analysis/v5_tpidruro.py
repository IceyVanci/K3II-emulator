# -*- coding: utf-8 -*-
# V-5：TPIDRURO（cp15 c13,c0,4）—— 内核调度器拿它当“当前 TCB 指针”。unicorn 支持吗？
import sys, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2
CODE = 0x10000
# 序列：mov r0,#0x1234 ; mcr p15,0,r0,c13,c0,4 ; mrc p15,0,r1,c13,c0,4 ; b .
code = [0xE3A00A4D, 0xEE0D0F70, 0xEE1D0F70, 0xEAFFFFFE]
mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
mu.mem_map(CODE, 0x1000)
mu.mem_write(CODE, b''.join(struct.pack('<I', w) for w in code))
mu.reg_write(UC_ARM_REG_R1, 0xFFFFFFFF)
try:
    mu.emu_start(CODE, CODE + (len(code) - 1) * 4, count=8)
    r0 = mu.reg_read(UC_ARM_REG_R0); r1 = mu.reg_read(UC_ARM_REG_R1)
    print('  mcr 写 r0=0x%08X ; mrc 读回 r1=0x%08X  ->  %s'
          % (r0, r1, 'OK（读回一致或至少非全 1）' if r1 not in (0xFFFFFFFF,) else '**mrc 没有生效**'))
except Exception as e:
    print('  抛异常: %s' % e)
print('')
# 再看 r2：TPIDRURW（c13,c0,2）
code2 = [0xE3A00A4D, 0xEE0D0F50, 0xEE1D0F50, 0xEAFFFFFE]
mu2 = Uc(UC_ARCH_ARM, UC_MODE_ARM)
mu2.mem_map(CODE, 0x1000)
mu2.mem_write(CODE, b''.join(struct.pack('<I', w) for w in code2))
mu2.reg_write(UC_ARM_REG_R2, 0xFFFFFFFF)
try:
    mu2.emu_start(CODE, CODE + (len(code2) - 1) * 4, count=8)
    print('  TPIDRURW：写 r0=0x%08X 读回 r2=0x%08X' % (mu2.reg_read(UC_ARM_REG_R0), mu2.reg_read(UC_ARM_REG_R2)))
except Exception as e:
    print('  TPIDRURW 抛异常: %s' % e)
