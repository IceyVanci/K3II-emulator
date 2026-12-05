# -*- coding: utf-8 -*-
# M2-N3：C-Core 各模式的 banked SP/LR —— 异常返回要用的栈是不是没初始化？
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1)
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True)
cpu.timer_enable = True; cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
MODES = [(0x10, 'USR'), (0x11, 'FIQ'), (0x12, 'IRQ'), (0x13, 'SVC'),
         (0x17, 'ABT'), (0x1B, 'UND'), (0x1F, 'SYS')]
def dump(tag):
    print('--- %s ---' % tag)
    saved = core.uc.reg_read(UC_ARM_REG_CPSR)
    for mode, name in MODES:
        core.uc.reg_write(UC_ARM_REG_CPSR, (saved & ~0x1F) | mode)
        sp = core.uc.reg_read(UC_ARM_REG_SP)
        lr = core.uc.reg_read(UC_ARM_REG_LR)
        print('   %-3s cpsr=0x%02X  sp=0x%08X  lr=0x%08X' % (name, mode, sp, lr))
    core.uc.reg_write(UC_ARM_REG_CPSR, saved)
dump('复位后（还没跑）')
print('')
for step in range(1, 400):
    r = core.run(max_ins=1000, timeout_s=8.0)
    if r['reason'] != 'count':
        print('停止: step=%d pc=0x%08X reason=%s' % (step, r['pc'], r['reason']))
        break
    if 0x40000000 <= r['pc'] < 0x40C00000:
        print('进入 DRAM: step=%d pc=0x%08X' % (step, r['pc']))
        break
    if step % 100 == 0:
        pass
dump('跑飞时')
