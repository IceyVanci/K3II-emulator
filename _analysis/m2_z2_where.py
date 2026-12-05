# -*- coding: utf-8 -*-
# M2-Z2: at dispatcher entry, find where the SVC instruction sits relative to LR.
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC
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
def u32(u, a):
    try: return int.from_bytes(bytes(u.mem_read(a & 0xFFFFFFFF, 4)), 'little')
    except Exception: return None
out = []
def on_disp(u, address, size, user):
    if len(out) >= 10: return
    lr = u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF
    pc = u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
    words = [(d, u32(u, lr + d)) for d in (-8, -4, 0, 4)]
    out.append((lr, pc, words))
uc.hook_add(UC_HOOK_CODE, on_disp, begin=0x020B4EC4, end=0x020B4EC4)
total = 0
r = None
for _ in range(6):
    r = core.run(max_ins=50_000, timeout_s=8.0)
    total += 50_000
print('ran %d svc=%s' % (total, dict(list(r['svc'].items())[:4])))
for lr, pc, words in out:
    print('  lr=0x%08X pc=0x%08X' % (lr, pc))
    for d, w in words:
        enc = ''
        if w is not None and (w & 0xFF000000) == 0xEF000000:
            enc = '   <-- ARM SVC #%d' % (w & 0xFFFFFF)
        print('      lr%+d = 0x%08X = %s%s' % (d, lr + d, ('0x%08X' % w) if w is not None else 'n/a', enc))
