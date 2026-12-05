# -*- coding: utf-8 -*-
# M2-O1：只观测 —— 0x020B5104-0x020B5134 这条捷径分支的条件从哪来。
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC)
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
REC = collections.Counter()
events = []
state = {'last': None}
def getr(idx):
    return uc.reg_read(idx) & 0xFFFFFFFF
def on_c(u, address, size, user):
    last = state['last']
    state['last'] = address
    if address == 0x020B5104 and len(events) < 40:
        sl = getr(10)  # SL = r10
        fp = getr(11)  # FP = r11
        try:
            b = bytes(u.mem_read((fp + sl) & 0xFFFFFFFF, 1))[0]
        except Exception:
            b = None
        events.append(('5104', sl, fp, b, getr(UC_ARM_REG_SP), getr(UC_ARM_REG_LR), getr(UC_ARM_REG_CPSR)))
    if address == 0x020B5134 and len(events) < 40:
        kind = 'shortcut' if last == 0x020B510C else 'normal'
        REC[kind] += 1
        events.append((kind, getr(10), getr(11), None, getr(UC_ARM_REG_SP), getr(UC_ARM_REG_LR), getr(UC_ARM_REG_CPSR)))
uc.hook_add(UC_HOOK_CODE, on_c, begin=0x020B5100, end=0x020B5140)
bad = None
for step in range(1, 600):
    r = core.run(max_ins=1000, timeout_s=8.0)
    if 0x40000000 <= r['pc'] < 0x40C00000:
        bad = (step, r['pc']); break
    if r['reason'] != 'count':
        print('停止: step=%d pc=0x%08X reason=%s' % (step, r['pc'], r['reason'])); break
print('进入 DRAM: %s' % (bad,))
print('到达 0x020B5134 的分类计数: %s' % dict(REC))
print('')
print('事件（kind, sl, fp, [fp+sl], sp, lr, cpsr）：')
for kind, sl, fp, b, sp, lr, cpsr in events[:40]:
    print('   %-9s sl=0x%08X fp=0x%08X [sl]=%s sp=0x%08X lr=0x%08X cpsr=0x%08X'
          % (kind, sl, fp, ('0x%02X' % b) if b is not None else 'n/a', sp, lr, cpsr))
