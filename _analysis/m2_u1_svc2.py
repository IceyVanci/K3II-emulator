# -*- coding: utf-8 -*-
# M2-U1: record SP + 5 stack words at each svc#2 handler entry; find first anomalous layout.
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_CPSR, UC_ARM_REG_LR
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True)
cpu.timer_enable = True; cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu, svc_entry='direct'); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
uc = core.uc
rec = []
def on_ret(u, address, size, user):
    sp = u.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF
    words = []
    for i in range(5):
        try:
            words.append(int.from_bytes(bytes(u.mem_read((sp + 4 * i) & 0xFFFFFFFF, 4)), 'little'))
        except Exception:
            words.append(None)
    if len(rec) < 4000:
        rec.append((sp, words, u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF,
                    u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF))
uc.hook_add(UC_HOOK_CODE, on_ret, begin=0x020B516C, end=0x020B516C)
total = 0
bad = None
for chunk in range(1, 40):
    r = core.run(max_ins=20_000, timeout_s=8.0)
    total += 20_000
    if r['reason'] != 'count':
        print('stopped reason=%s pc=0x%08X' % (r['reason'], r['pc'])); break
    if 0x40000000 <= r['pc'] < 0x40C00000:
        bad = (total, r['pc']); break
print('ran %d ins; svc#2 handler entered %d times; derail=%s' % (total, len(rec), bad))
def dramy(w):
    return w is not None and 0x40000000 <= w < 0x40C00000
first_bad = None
for idx, item in enumerate(rec):
    if any(dramy(w) for w in item[1]):
        first_bad = idx
        break
print('first index with a DRAM word on stack: %s' % first_bad)
print('')
show = list(range(min(4, len(rec))))
if first_bad is not None:
    show += list(range(max(0, first_bad - 2), min(len(rec), first_bad + 4)))
seen = set()
for idx in show:
    if idx in seen or idx >= len(rec): continue
    seen.add(idx)
    sp, words, cpsr, lr = rec[idx]
    print('  #%-4d sp=0x%08X cpsr=0x%08X lr=0x%08X words=%s'
          % (idx, sp, cpsr, lr, ['0x%08X' % w if w is not None else 'n/a' for w in words]))
