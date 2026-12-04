# -*- coding: utf-8 -*-
# T-24b：正确测试 `ldm sp,{lr}^` —— 它加载的是 **User 模式**的 LR，不是当前 bank 的。
#   步骤：SYS 模式设 LR；切 IRQ；执行 ldm sp,{lr}^；切回 SYS；读 LR。
import sys, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR
CODE, STACK = 0x10000, 0x20000
code = [
    0xE321F0D2,   # msr cpsr_c, #0xD2  -> IRQ, I/F masked
    0xE8DD4000,   # ldmia sp, {lr}^
    0xE321F0DF,   # msr cpsr_c, #0xDF  -> SYS
    0xEAFFFFFE,   # b .
]
mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
mu.mem_map(CODE, 0x1000); mu.mem_map(STACK, 0x1000)
mu.mem_write(CODE, b''.join(struct.pack('<I', w) for w in code))
for mode, lr in ((0x1F, 0x111), (0x12, 0x222)):
    mu2 = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    mu2.mem_map(CODE, 0x1000); mu2.mem_map(STACK, 0x1000)
    mu2.mem_write(CODE, b''.join(struct.pack('<I', w) for w in code))
    mu2.mem_write(STACK, struct.pack('<II', 0x2222 if mode == 0x1F else 0x1111, 0))
    mu2.reg_write(UC_ARM_REG_CPSR, mode | 0xC0)
    mu2.reg_write(UC_ARM_REG_SP, STACK)
    mu2.reg_write(UC_ARM_REG_LR, 0xAAAA)
    mu2.emu_start(CODE, CODE + len(code) * 4 - 4, count=12)
    got = mu2.reg_read(UC_ARM_REG_LR)
    src = 0x2222 if mode == 0x1F else 0x1111
    print('   从 %s 模式开始，栈上值 0x%04X -> 结束时 (SYS 模式) LR = 0x%08X  %s'
          % ('SYS' if mode == 0x1F else 'IRQ', src, got,
             'OK（^ 生效）' if got == src else '**^ 没生效**'))
