# probe_a9.py — 用 Unicorn 原生的 Cortex-A9 模型，验证能否无注入通过 MIDR 门禁
import sys
from unicorn import *
from unicorn.arm_const import *

BASE = 0x02000000
IMG = open(sys.argv[1],'rb').read()

# 1) 选 A9 模型后，MIDR 是什么
mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
mu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
print('cpu_model =', mu.ctl_get_cpu_model(), '(A9 常量 =', UC_CPU_ARM_CORTEX_A9, ')')
mu.mem_map(0x1000, 0x1000)
mu.mem_write(0x1000, bytes.fromhex('100f10ee feffffea'))
mu.emu_start(0x1000, 0, 0, 1)
midr = mu.reg_read(UC_ARM_REG_R0)
print('MIDR = 0x%08x   & 0xFFF0 = 0x%08x   (期望 0xC090)' % (midr, midr & 0xFFF0))

# 2) 真实镜像：不注入任何东西，跑 20 万条
m = Uc(UC_ARCH_ARM, UC_MODE_ARM)
m.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
m.mem_map(BASE, 0x04000000 - BASE)
m.mem_map(0xC0000000, 0x00010000)
m.mem_write(BASE, IMG)
unmapped = []
def h_unmapped(uc, access, address, size, value, user):
    unmapped.append((address, access, uc.reg_read(UC_ARM_REG_PC)))
    return False
m.hook_add(UC_HOOK_MEM_UNMAPPED, h_unmapped)
cnt = [0]
def h_code(uc, address, size, user):
    cnt[0] += 1
m.hook_add(UC_HOOK_CODE, h_code)
try:
    m.emu_start(BASE + 0x200, 0, 0, 200000)
    print('emu 正常结束')
except UcError as e:
    print('UcError:', e)
print('执行指令数:', cnt[0])
print('PC = 0x%08x' % m.reg_read(UC_ARM_REG_PC))
print('未映射访问:', len(unmapped))
for u in unmapped[:15]:
    print('  addr=0x%08x access=%d pc=0x%08x' % u)