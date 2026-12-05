# -*- coding: utf-8 -*-
# S1-b：那些**发事件的上层函数**在整场启动里到底有没有被执行？
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
WATCH = {0x0214CCF0: 'w1 调用者A', 0x0214CC60: 'w1 调用者B',
         0x02150270: 'w3/w5 调用者', 0x02150398: 'w3 调用者',
         0x0214FFB0: 'w4 调用者', 0x0214FB80: 'w5 调用者A',
         0x0214FD10: 'w5 调用者B', 0x0212A6E0: 'event_set',
         0x0213F270: 'wake_all', 0x0212A9C8: 'event_wait'}
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
hits = collections.Counter(); first = {}
def on_c(u, address, size, user):
    n = WATCH[address]
    hits[n] += 1
    if n not in first: first[n] = (cpu.ins, cpu.timer_ticks)
for a in WATCH:
    cpu.mu.hook_add(UC_HOOK_CODE, on_c, begin=a, end=a)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print('A9 跑到 ins=%d ticks=%d' % (cpu.ins, cpu.timer_ticks))
print('')
print('%-16s %8s  %s' % ('函数', '执行次数', '首次'))
for a, n in WATCH.items():
    f = first.get(n)
    print('%-16s %8d  %s' % (n, hits.get(n, 0), ('ins=%d t=%d' % f) if f else ''))
