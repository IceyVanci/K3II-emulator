# -*- coding: utf-8 -*-
# T-23：记录“执行进入 0x40008000-0x40008FFF”的每一次，带 lr/sp —— 这就是跑飞的入口。
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_CPSR
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
WIN = (0xC0000000, 0xC0010000); DRAM = (0x40000000, 0x40C00000)
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
cpu._stop_reason = ''; cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1]-WIN[0])))
core.uc.mem_write(DRAM[0], bytes(cpu.mu.mem_read(DRAM[0], DRAM[1]-DRAM[0])))
ent = []
def on_c(u, address, size, user):
    if len(ent) < 40:
        ent.append((address, u.reg_read(UC_ARM_REG_LR), u.reg_read(UC_ARM_REG_SP), u.reg_read(UC_ARM_REG_CPSR)))
core.uc.hook_add(UC_HOOK_CODE, on_c, begin=0x40008000, end=0x40008FFF)
# 再记录所有进入 0x40000000 以上的“非顺序”跳转
prev = [None]
jumps = []
def on_any(u, address, size, user):
    p = prev[0]
    if p is not None and address < 0x40000000 and 0x40000000 <= address < 0x40C00000:
        if len(jumps) < 20:
            jumps.append((p, address, u.reg_read(UC_ARM_REG_LR), u.reg_read(UC_ARM_REG_SP)))
    prev[0] = address
core.uc.hook_add(UC_HOOK_CODE, on_any, begin=0, end=0xFFFFFFFF)
for step in range(1, 200):
    r = core.run(max_ins=10000, timeout_s=10.0)
    if r['reason'] != 'count': break
print('第二核跑到约 %d 条，停止=%s pc=0x%08X' % (step*10000, r['reason'], r['pc']))
print('')
print('== 执行进入 0x40008000-0x40008FFF 的每一次（最多 40）==')
if not ent: print('   （没有）')
for a, lr, sp, cpsr in ent[:20]:
    print('   pc=0x%08X  lr=0x%08X  sp=0x%08X  mode=0x%02X' % (a, lr, sp, cpsr & 0x1F))
print('   共 %d 条' % len(ent))
print('')
print('== 从 ROM/SRAM 跳进 DRAM 的转移（最多 20）==')
if not jumps: print('   （没有）')
for p, a, lr, sp in jumps[:10]:
    print('   0x%08X -> 0x%08X  lr=0x%08X sp=0x%08X' % (p, a, lr, sp))
