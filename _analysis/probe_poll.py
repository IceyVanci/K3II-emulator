# probe_poll.py — 补桩后固件卡在等什么？（按地址统计访问）
import sys, collections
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
stub = set(); acc = collections.Counter(); writers = {}
count = [0]
def in_stub(a):
    p = a & ~0xFFF
    return p in stub
def h_unmapped(uc, access, address, size, value, user):
    p = address & ~0xFFF
    if p not in stub:
        try: mu.mem_map(p, 0x1000)
        except UcError: pass
        stub.add(p)
    return True
def h_rw(uc, access, address, size, value, user):
    if in_stub(address):
        key = ('R' if access==UC_MEM_READ else 'W', address)
        acc[key] += 1
        if access == UC_MEM_WRITE and address not in writers:
            writers[address] = (count[0], uc.reg_read(UC_ARM_REG_PC), value)
def h_code(uc, address, size, user):
    count[0] += 1
    if count[0] >= MAX: uc.emu_stop()
mu.hook_add(UC_HOOK_MEM_UNMAPPED, h_unmapped)
mu.hook_add(UC_HOOK_MEM_READ, h_rw)
mu.hook_add(UC_HOOK_MEM_WRITE, h_rw)
mu.hook_add(UC_HOOK_CODE, h_code)
try: mu.emu_start(BASE+0x200, 0, 0, MAX)
except UcError as e: print('UcError:', e)
print('指令 %d  PC=0x%08x  补桩页 %d' % (count[0], mu.reg_read(UC_ARM_REG_PC), len(stub)))
print('')
print('== 补桩页上访问最频繁的地址（TOP 20）==')
for (k, a), c in acc.most_common(20):
    w = writers.get(a)
    ws = ('  首次写: #%d pc=0x%08x val=0x%x' % w) if w else '  (只读)'
    print('  %s 0x%08x  x%-8d%s' % (k, a, c, ws))