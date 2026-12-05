# -*- coding: utf-8 -*-
# M2-X4: sample bad-number cases AFTER 800k ins (where 14164 shows up).
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R2, UC_ARM_REG_LR, UC_ARM_REG_CPSR
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True)
cpu.timer_enable = True; cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu, svc_entry='lr_pc'); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
uc = core.uc
state = {'on': False}
samples = []
cnt = collections.Counter()
def u32(u, a):
    try: return int.from_bytes(bytes(u.mem_read(a & 0xFFFFFFFF, 4)), 'little')
    except Exception: return None
def on_disp(u, address, size, user):
    if not state['on']: return
    r2 = u.reg_read(UC_ARM_REG_R2) & 0xFFFFFF
    cnt[0] += 1
    if r2 <= 5:
        cnt['ok'] += 1
        return
    cnt['bad'] += 1
    if len(samples) >= 5: return
    lr = u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF
    words = [(lr + d, u32(u, lr + d)) for d in (-8, -4, 0, 4)]
    samples.append((lr, r2, words, u.reg_read(UC_ARM_REG_CPSR) & 0x1F))
uc.hook_add(UC_HOOK_CODE, on_disp, begin=0x020B4ED0, end=0x020B4ED0)
total = 0
while total < 1_200_000:
    r = core.run(max_ins=50_000, timeout_s=8.0)
    total += 50_000
    if total >= 800_000: state['on'] = True
    if r['reason'] != 'count': break
print('after 800k: dispatcher calls=%d ok=%d bad=%d' % (cnt[0], cnt['ok'], cnt['bad']))
for lr, r2, words, mode in samples:
    print('  lr=0x%08X number=0x%06X mode=0x%02X' % (lr, r2, mode))
    for a, w in words:
        mark = '  <- ARMV SVC' if (w is not None and (w & 0xFF000000) == 0xEF000000) else ''
        print('      [0x%08X] = %s%s' % (a, ('0x%08X' % w) if w is not None else 'n/a', mark))
