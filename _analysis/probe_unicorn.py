# probe_unicorn.py — 可行性探针：Unicorn 能否执行 K-3 II 镜像（计划验证用，非实现）
import sys, json, collections
from unicorn import *
from unicorn.arm_const import *

BASE = 0x02000000
IMG = open(sys.argv[1], 'rb').read()
N = int(sys.argv[2]) if len(sys.argv) > 2 else 10000

mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
# 映射镜像（含头部+主镜像）与 SRAM
mu.mem_map(BASE, 0x04000000 - BASE)   # 0x02000000..0x04000000 (32 MiB)
mu.mem_map(0xC0000000, 0x00010000)    # SRAM 64 KiB
mu.mem_write(BASE, IMG)

# 读 MIDR（模拟器侧读一次，看看 Unicorn 的 CPU 模型是什么）
cpsr = mu.reg_read(UC_ARM_REG_CPSR)
print('CPSR=0x%08x  mode=%d' % (cpsr, cpsr & 0x1f))

unmapped = []
codes = collections.Counter()

def h_unmapped(uc, access, address, size, value, user):
    unmapped.append((address, size, access, uc.reg_read(UC_ARM_REG_PC)))
    return False   # 停止

def h_code(uc, address, size, user):
    codes[address] += 1
    if sum(codes.values()) >= N:
        uc.emu_stop()

mu.hook_add(UC_HOOK_MEM_UNMAPPED, h_unmapped)
mu.hook_add(UC_HOOK_CODE, h_code)

try:
    mu.emu_start(BASE + 0x200, 0, 0, N)
    print('emulation ended normally')
except UcError as e:
    print('UcError:', e)

executed = sum(codes.values())
print('executed instructions:', executed)
print('pc now = 0x%08x' % mu.reg_read(UC_ARM_REG_PC))
print('r0=0x%08x r1=0x%08x' % (mu.reg_read(UC_ARM_REG_R0), mu.reg_read(UC_ARM_REG_R1)))
print('unmapped accesses:', len(unmapped))
for u in unmapped[:12]:
    print('  addr=0x%08x size=%d access=%d pc=0x%08x' % u)
hot = codes.most_common(5)
print('hottest PCs:', ', '.join('0x%08x x%d' % (a, c) for a, c in hot))