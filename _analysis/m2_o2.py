# -*- coding: utf-8 -*-
# M2-O2：直接看 0x020B5134 那条 pop 会弹出什么（SP 处 5 个字），以及模式。
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_PC, UC_ARM_REG_R10, UC_ARM_REG_R11)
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
events = []
lastpc = {'v': None}
def on_c(u, address, size, user):
    prev = lastpc['v']
    lastpc['v'] = address
    if address == 0x020B5134 and len(events) < 12:
        sp = u.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF
        cpsr = u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF
        words = []
        for i in range(5):
            try:
                words.append(int.from_bytes(bytes(u.mem_read((sp + 4 * i) & 0xFFFFFFFF, 4)), 'little'))
            except Exception:
                words.append(None)
        events.append((prev, sp, cpsr, u.reg_read(UC_ARM_REG_R10) & 0xFFFFFFFF,
                       u.reg_read(UC_ARM_REG_R11) & 0xFFFFFFFF, words))
uc.hook_add(UC_HOOK_CODE, on_c, begin=0x020B5100, end=0x020B5140)
bad = None
for step in range(1, 700):
    r = core.run(max_ins=1000, timeout_s=8.0)
    if 0x40000000 <= r['pc'] < 0x40C00000:
        bad = (step, r['pc']); break
    if r['reason'] != 'count':
        print('停止: step=%d pc=0x%08X reason=%s' % (step, r['pc'], r['reason'])); break
print('进入 DRAM: pc=0x%08X（step=%d）' % (bad[1], bad[0]) if bad else '未进入 DRAM')
print('')
for prev, sp, cpsr, r10, r11, words in events:
    print('   来自 0x%08X  sp=0x%08X cpsr=0x%08X(mode 0x%02X) r10=0x%08X r11=0x%08X'
          % (prev, sp, cpsr, cpsr & 0x1F, r10, r11))
    print('      将弹出的 5 个字: %s' % ['0x%08X' % w if w is not None else 'n/a' for w in words])
