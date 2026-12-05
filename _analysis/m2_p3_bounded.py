# -*- coding: utf-8 -*-
# M2-P3：vector 模式有界测试 —— 只问「能不能越过 41.9 万条那个跑飞点」。
import sys, os, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
mode = sys.argv[1] if len(sys.argv) > 1 else 'vector'
limit = int(sys.argv[2]) if len(sys.argv) > 2 else 700_000
cpu = Cpu(img, mode='strict', with_devices=True)
cpu.timer_enable = True; cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu, svc_entry=mode)
core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
t0 = time.time()
total = 0
stop = None
while total < limit:
    r = core.run(max_ins=20_000, timeout_s=8.0)
    total += 20_000
    if r['reason'] != 'count':
        stop = ('reason=%s' % r['reason'], r['pc'], total); break
    if 0x40000000 <= r['pc'] < 0x40C00000:
        stop = ('dram', r['pc'], total); break
    if time.time() - t0 > 240:
        stop = ('timeout', r['pc'], total); break
print('%s: 跑到 %d 条，用时 %.1f 秒，结束=%s，svc=%s'
      % (mode, total, time.time() - t0, stop, dict(list(r['svc'].items())[:6])))
