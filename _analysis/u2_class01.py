# -*- coding: utf-8 -*-
# U-2：C01（槽 2，run=0x028208C8）到底在写哪些外设？—— 认定它的身份。
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ, UcError
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_PC
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')),
                   mode='strict', with_devices=True)
mu = cpu.mu
SENT = 0x40BFF000; STACK = 0x40380000
mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
w = collections.Counter(); wpc = {}
r = collections.Counter(); rpc = {}
def on_w(u, a_, address, size, value, user):
    w[address] += 1; wpc.setdefault(address, u.reg_read(UC_ARM_REG_PC))
def on_r(u, a_, address, size, value, user):
    r[address] += 1; rpc.setdefault(address, u.reg_read(UC_ARM_REG_PC))
mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=0xC0000000, end=0xFFFFFFFF)
mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=0x20000000, end=0x2FFFFFFF)
mu.hook_add(UC_HOOK_MEM_READ, on_r, begin=0xC0000000, end=0xFFFFFFFF)
mu.hook_add(UC_HOOK_MEM_READ, on_r, begin=0x20000000, end=0x2FFFFFFF)
tcb = 0x409F8008 + 2 * 0xF0
obj = int.from_bytes(bytes(mu.mem_read(tcb + 0x0C, 4)), 'little')
print('C01 对象 = 0x%08X, run = 0x028208C8' % obj)
mu.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
mu.reg_write(UC_ARM_REG_SP, STACK)
mu.reg_write(UC_ARM_REG_LR, SENT)
mu.reg_write(UC_ARM_REG_R0, obj)
cpu.timer_enable = False
try:
    mu.emu_start(0x028208C8, SENT, count=300000)
    print('  跑完了（到哨兵）')
except UcError as e:
    print('  停止: %s' % e)
print('')
print('== 写（按地址）==')
for a, n in w.most_common(20):
    print('   0x%08X  %4d 次  pc=0x%08X' % (a, n, wpc[a]))
print('')
print('== 读（按地址）==')
for a, n in r.most_common(20):
    print('   0x%08X  %4d 次  pc=0x%08X' % (a, n, rpc[a]))
