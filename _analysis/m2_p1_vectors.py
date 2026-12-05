# -*- coding: utf-8 -*-
# M2-P1：C-Core 跑起来之后，它自己的向量表变成什么？
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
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
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a, 4)), 'little')
    except Exception: return None
names = ['Reset', 'Undef', 'SVC', 'PrefAbort', 'DataAbort', 'Reserved', 'IRQ', 'FIQ']
def dump(tag):
    vals = [u32(i * 4) or 0 for i in range(8)]
    print('%-14s %s' % (tag, '  '.join('%s=0x%08X' % (n, v) for n, v in zip(names, vals))))
dump('复位后')
run = 0
for chunk in range(1, 41):
    r = core.run(max_ins=10_000, timeout_s=8.0)
    run += 10_000
    if chunk in (5, 10, 20, 30, 40):
        dump('跑到 %dk' % (run // 1000))
    if r['reason'] != 'count':
        print('停止: pc=0x%08X reason=%s' % (r['pc'], r['reason']))
        break
    if 0x40000000 <= r['pc'] < 0x40C00000:
        dump('跑飞时')
        print('跑飞 pc=0x%08X（约 %d 条）' % (r['pc'], run))
        break
