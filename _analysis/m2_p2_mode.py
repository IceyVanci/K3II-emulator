# -*- coding: utf-8 -*-
# M2-P2：对比 direct vs vector 两种 SVC 入口，谁能跑得更远。
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
def run_case(mode):
    cpu = Cpu(img, mode='strict', with_devices=True)
    cpu.timer_enable = True; cpu._stop_reason = ''
    cpu.run(entry=0x02000200, max_ins=1_000_000)
    core = SecondCore(cpu, svc_entry=mode)
    core.reset()
    WIN = (0xC0000000, 0xC0010000)
    core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
    total = 0
    stop = None
    for chunk in range(1, 3001):
        r = core.run(max_ins=1000, timeout_s=8.0)
        total += 1000
        if r['reason'] != 'count':
            stop = ('reason', r['reason'], r['pc'], total); break
        if 0x40000000 <= r['pc'] < 0x40C00000:
            stop = ('dram', r['pc'], total); break
    print('%-7s 跑到 %d 条；结束=%s；svc=%s' % (mode, total, stop, r['svc']))
    return stop
a = run_case('direct')
print('')
b = run_case('vector')
print('')
print('结论：direct -> %s ; vector -> %s' % (a, b))
