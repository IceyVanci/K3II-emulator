# -*- coding: utf-8 -*-
# M2-X2: compare direct / lr_pc / auto.
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R2
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
def run_case(mode, limit=1_000_000):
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
        r = core.run(max_ins=50_000, timeout_s=8.0)
        total += 50_000
        if r['reason'] != 'count': break
        if 0x40000000 <= r['pc'] < 0x40C00000:
            bad = (total, r['pc']); break
    ok = sum(v for k, v in num.items() if k <= 5)
    print('%-7s ran %d derail=%s dispatcher calls=%d valid(<=5)=%d %s'
          % (mode, total, bad, sum(num.values()), ok, dict(num.most_common(5))))
run_case('direct', 500_000)
run_case('lr_pc', 1_000_000)
run_case('auto', 1_000_000)
