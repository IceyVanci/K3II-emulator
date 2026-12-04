# probe_midr.py — MIDR 门禁的绕过验证（计划验证用）
import sys, struct
from unicorn import *
from unicorn.arm_const import *

BASE = 0x02000000
IMG = open(sys.argv[1],'rb').read()

# --- 1) Unicorn 自己报的 MIDR 到底是什么 ---
mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
mu.mem_map(0x1000, 0x1000)
stub = bytes.fromhex('100f10ee feffffea')   # mrc p15,0,r0,c0,c0,0 ; b .
mu.mem_write(0x1000, stub)
mu.emu_start(0x1000, 0, 0, 1)
midr = mu.reg_read(UC_ARM_REG_R0)
print('Unicorn 报告的 MIDR = 0x%08x' % midr)
print('  MIDR & 0xFFF0 = 0x%08x  (固件期望 0x0000C090)' % (midr & 0xFFF0))
print('  part number   = 0x%03x' % ((midr >> 4) & 0xFFF))

# --- 2) 可用的 CPU 模型常量 ---
import unicorn
models = [x for x in dir(unicorn) if x.startswith('UC_CPU_ARM')]
print('CPU 模型常量:', ', '.join(models) if models else '(无)')
print('Uc 是否有 ctl:', [m for m in dir(Uc) if 'ctl' in m.lower()])

# --- 3) 用代码钩子注入 MIDR，看能否过闸 ---
mu2 = Uc(UC_ARCH_ARM, UC_MODE_ARM)
mu2.mem_map(BASE, 0x04000000 - BASE)
mu2.mem_map(0xC0000000, 0x10000)
mu2.mem_write(BASE, IMG)
injected = [0]
def h_code(uc, address, size, user):
    if address == BASE + 0x20c:
        uc.reg_write(UC_ARM_REG_R0, 0x413FC090)
        uc.reg_write(UC_ARM_REG_PC, address + 4)
        injected[0] += 1
mu2.hook_add(UC_HOOK_CODE, h_code)
trace = []
def h_trace(uc, address, size, user):
    if len(trace) < 40 and address not in trace: trace.append(address)
mu2.hook_add(UC_HOOK_CODE, h_trace)
mu2.emu_start(BASE + 0x200, 0, 0, 3000)
print('')
print('注入 MIDR 次数:', injected[0])
print('PC 现在 = 0x%08x' % mu2.reg_read(UC_ARM_REG_PC))
print('前 40 个不同 PC:', ' '.join('0x%x' % a for a in trace))
stopped_at = mu2.reg_read(UC_ARM_REG_PC)
print('是否卡在失败路径 0x02000420-0x430 区间:', 0x02000420 <= stopped_at <= 0x02000440)