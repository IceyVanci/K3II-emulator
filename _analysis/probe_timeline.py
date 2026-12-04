# probe_timeline.py — 自动补桩，产出固件「首次接触硬件」的时间线（计划验证用）
import sys, time
from unicorn import *
from unicorn.arm_const import *

BASE = 0x02000000
IMG = open(sys.argv[1],'rb').read()
MAX = int(sys.argv[2]) if len(sys.argv)>2 else 2000000

mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
mu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
mu.mem_map(BASE, 0x04000000 - BASE)
mu.mem_map(0xC0000000, 0x10000)
mu.mem_write(BASE, IMG)

PAGE = 0x1000
mapped = set()
timeline = []   # (指令序号, 地址, 页, 访问类型, pc)
count = [0]
start = time.time()

def ensure(addr):
    p = addr & ~(PAGE-1)
    if p in mapped: return True
    try:
        mu.mem_map(p, PAGE)
        mapped.add(p)
        return False   # 表示是首次
    except UcError:
        mapped.add(p)
        return True

def h_unmapped(uc, access, address, size, value, user):
    first = not ensure(address)
    if first:
        timeline.append((count[0], address, address & ~(PAGE-1), access, uc.reg_read(UC_ARM_REG_PC)))
    return True

def h_code(uc, address, size, user):
    count[0] += 1
    if count[0] >= MAX:
        uc.emu_stop()

mu.hook_add(UC_HOOK_MEM_UNMAPPED, h_unmapped)
mu.hook_add(UC_HOOK_CODE, h_code)
try:
    mu.emu_start(BASE + 0x200, 0, 0, MAX)
except UcError as e:
    print('UcError:', e)
dt = time.time() - start
print('执行指令: %d  耗时: %.1fs  速度: %.0f KIPS' % (count[0], dt, count[0]/dt/1000 if dt>0 else 0))
print('PC = 0x%08x' % mu.reg_read(UC_ARM_REG_PC))
print('首次接触的 4KiB 页数: %d' % len(timeline))
print('')
print('== 硬件首次接触时间线（序号 | 页地址 | 访问 | PC）==')
seen = set()
for t in timeline:
    key = t[2]
    tag = '' if key not in seen else ' (同页再次)'
    seen.add(key)
    kind = {1:'READ',16:'FETCH',17:'WRITE'}.get(t[3], str(t[3]))
    print('  #%-8d 0x%08x  %-5s  pc=0x%08x%s' % (t[0], t[1], kind, t[4], tag))
    if len(seen) > 60:
        print('  ... 省略'); break