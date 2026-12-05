# -*- coding: utf-8 -*-
# M2-O4：只抓“把 0x40008120 / 0x4000811C 写进内存”的那几条指令。
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC)
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True)
cpu.timer_enable = True; cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
uc = core.uc
WANT = (0x40008120, 0x4000811C)
hits = []
def on_w(u, access, address, size, value, user):
    v = value & 0xFFFFFFFF
    if v in WANT and len(hits) < 40:
        hits.append((v, address, size, u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
                     u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF,
                     u.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF,
                     u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF))
uc.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=0x00000000, end=0xFFFFFFFF)
bad = None
for step in range(1, 700):
    r = core.run(max_ins=1000, timeout_s=8.0)
    if r['reason'] != 'count':
        print('停止: step=%d pc=0x%08X reason=%s' % (step, r['pc'], r['reason'])); break
    if 0x40008000 <= r['pc'] < 0x4000A000 and step > 400:
        bad = (step, r['pc']); break
print('进入 DRAM: %s' % (bad,))
print('')
print('写 0x40008120 / 0x4000811C 的记录（值, 目的地址, 大小, pc, cpsr, sp, lr）：')
if not hits:
    print('   （没有抓到）')
for v, address, size, pc, cpsr, sp, lr in hits:
    print('   值=0x%08X -> [0x%08X] (%d)  pc=0x%08X cpsr=0x%08X sp=0x%08X lr=0x%08X'
          % (v, address, size, pc, cpsr, sp, lr))
