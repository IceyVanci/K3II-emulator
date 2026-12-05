# -*- coding: utf-8 -*-
# M2-U3: test svc_entry='lr_pc' (LR = pc instead of pc+4).
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R2, UC_ARM_REG_LR
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
def run_case(mode, limit=420_000):
    cpu = Cpu(img, mode='strict', with_devices=True)
    cpu.timer_enable = True; cpu._stop_reason = ''
    cpu.run(entry=0x02000200, max_ins=1_000_000)
    core = SecondCore(cpu, svc_entry=mode); core.reset()
    WIN = (0xC0000000, 0xC0010000)
    core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
    uc = core.uc
    num = collections.Counter()
    def on_disp(u, address, size, user):
        num[u.reg_read(UC_ARM_REG_R2) & 0xFFFFFF] += 1
    uc.hook_add(UC_HOOK_CODE, on_disp, begin=0x020B4ED0, end=0x020B4ED0)
    total = 0; bad = None; r = None
    while total < limit:
        r = core.run(max_ins=20_000, timeout_s=8.0)
        total += 20_000
        if r['reason'] != 'count': break
        if 0x40000000 <= r['pc'] < 0x40C00000:
            bad = (total, r['pc']); break
    print('%-7s ran %d derail=%s svc=%s' % (mode, total, bad, dict(list(r['svc'].items())[:5])))
    print('        numbers seen by dispatcher: %s' % dict(num.most_common(6)))
run_case('direct')
run_case('lr_pc')
