# -*- coding: utf-8 -*-
# M2-R2：搞清 UC_HOOK_INTR 里写 PC 到底生效不生效 —— 直接数 0x08 与 0x020B4EC4 的取指次数。
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
def run_case(mode, limit=200_000):
    cpu = Cpu(img, mode='strict', with_devices=True)
    cpu.timer_enable = True; cpu._stop_reason = ''
    cpu.run(entry=0x02000200, max_ins=1_000_000)
    core = SecondCore(cpu, svc_entry=mode); core.reset()
    WIN = (0xC0000000, 0xC0010000)
    core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
    uc = core.uc
    hits = collections.Counter()
    def mk(name):
        def f(u, a, sz, user): hits[name] += 1
        return f
    uc.hook_add(UC_HOOK_CODE, mk('vec08'), begin=0x00000008, end=0x00000008)
    uc.hook_add(UC_HOOK_CODE, mk('disp'), begin=0x020B4EC4, end=0x020B4EC4)
    uc.hook_add(UC_HOOK_CODE, mk('itcm377c'), begin=0x0000377C, end=0x0000377C)
    total = 0
    last = 0
    while total < limit:
        r = core.run(max_ins=20_000, timeout_s=8.0)
        total += 20_000
        last = r['pc']
        if r['reason'] != 'count': break
        if 0x40000000 <= r['pc'] < 0x40C00000:
            print('  %s: 在 %d 条进入 DRAM pc=0x%08X' % (mode, total, r['pc'])); break
    print('  %-7s 跑到 %d 条  pc=0x%08X  命中: %s  svc=%s'
          % (mode, total, last, dict(hits), dict(list(r['svc'].items())[:5])))
run_case('direct')
run_case('vector')
