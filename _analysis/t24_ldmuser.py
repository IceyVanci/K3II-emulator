# -*- coding: utf-8 -*-
# T-24：`ldm sp,{lr}^`（^ = 访问 User 模式寄存器）在 unicorn 里语义对不对？
import sys, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_PC)
CODE, STACK = 0x10000, 0x20000
def build(code_words, stack_words, mode, lr0):
    mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    mu.mem_map(CODE, 0x1000); mu.mem_map(STACK, 0x1000)
    mu.mem_write(CODE, b''.join(struct.pack('<I', w) for w in code_words))
    mu.mem_write(STACK, b''.join(struct.pack('<I', w) for w in stack_words))
    mu.reg_write(UC_ARM_REG_CPSR, mode)
    mu.reg_write(UC_ARM_REG_SP, STACK)
    mu.reg_write(UC_ARM_REG_LR, lr0)
    return mu
# 场景 A：当前就在 IRQ 模式，执行 ldm sp,{lr}^ 后再 bx lr
#   代码: 0x10000 ldm sp,{lr}^  ；0x10004 bx lr ；0x10008 b 0x10008
code = [0xE8DD4000, 0xE12FFF1E, 0xEAFFFFFE]
stack = [0x00010008, 0xDEADBEEF]
mu = build(code, stack, 0x12 | 0xC0, 0xAAAAAAAA)
mu.emu_start(CODE, 0x10008, count=6)
print('=== A: 当前 IRQ 模式，ldm sp,{lr}^ ===')
print('   执行后 LR = 0x%08X  期望 0x%08X  判定: %s'
      % (mu.reg_read(UC_ARM_REG_LR), 0x10008,
         'OK' if mu.reg_read(UC_ARM_REG_LR) == 0x10008 else '**不符**'))
print('')
# 场景 B：同一条指令在 SVC 模式下执行（第二核的分派器就在 SVC 模式）
mu = build(code, stack, 0x13 | 0xC0, 0xAAAAAAAA)
mu.emu_start(CODE, 0x10008, count=6)
print('=== B: 当前 SVC 模式，ldm sp,{lr}^ ===')
print('   执行后 LR = 0x%08X  期望 0x%08X  判定: %s'
      % (mu.reg_read(UC_ARM_REG_LR), 0x10008,
         'OK' if mu.reg_read(UC_ARM_REG_LR) == 0x10008 else '**不符**'))
print('')
# 场景 C：ldm sp,{sp}^ （把栈指针本身从 User 模式读出来）
code2 = [0xE8DD8000, 0xEAFFFFFE]   # ldm sp,{sp}^ ; b .
stack2 = [0x00020080]
mu = build(code2, stack2, 0x13 | 0xC0, 0)
try:
    mu.emu_start(CODE, 0x10004, count=4)
    print('=== C: ldm sp,{sp}^ ===')
    print('   执行后 SP = 0x%08X  期望 0x00020080  判定: %s'
          % (mu.reg_read(UC_ARM_REG_SP),
             'OK' if mu.reg_read(UC_ARM_REG_SP) == 0x20080 else '**不符**'))
except Exception as e:
    print('=== C: ldm sp,{sp}^ 抛异常: %s ===' % e)
