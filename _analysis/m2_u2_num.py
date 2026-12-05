# -*- coding: utf-8 -*-
# M2-U2: at the dispatcher, check what SVC number it actually reads from [lr-4].
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R2, UC_ARM_REG_PC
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
num = collections.Counter()
samples = []
def on_disp(u, address, size, user):
    r2 = u.reg_read(UC_ARM_REG_R2) & 0xFFFFFFFF
    lr = u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF
    n = (r2 & 0xFFFFFF) if r2 <= 0xFFFFFF else (r2 & 0xFFFFFF)
    num[n] += 1
    if len(samples) < 8:
        samples.append((address, lr, r2, n))
uc.hook_add(UC_HOOK_CODE, on_disp, begin=0x020B4ED0, end=0x020B4ED0)
total = 0
bad = None
for chunk in range(1, 40):
    r = core.run(max_ins=20_000, timeout_s=8.0)
    total += 20_000
    if r['reason'] != 'count': break
    if 0x40000000 <= r['pc'] < 0x40C00000:
        bad = (total, r['pc']); break
print('ran %d; derail=%s' % (total, bad))
print('svc numbers read by dispatcher (r2 after bic): %s' % dict(num.most_common(8)))
print('')
for address, lr, r2, n in samples:
    print('   at 0x%08X: lr=0x%08X r2=0x%08X -> number %d' % (address, lr, r2, n))
