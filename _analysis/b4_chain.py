# -*- coding: utf-8 -*-
# B4：沿 s1c 追出的那条链，逐点看它在启动里跑到哪一步就断了。
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
WATCH = [(0x022E7CEC, '1 层根 init 包装'), (0x0213C400, '2 层'), (0x02141884, '3 层'),
         (0x02147CC0, '4 层'), (0x02146C48, '5 层'), (0x02150270, '6 层（发事件上层）'),
         (0x0212A6E0, '7 层 event_set')]
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
hits = collections.Counter(); first = {}
def on_c(u, address, size, user):
    for a, n in WATCH:
        if a == address:
            hits[n] += 1
            if n not in first: first[n] = (cpu.ins, cpu.timer_ticks)
for a, _ in WATCH:
    cpu.mu.hook_add(UC_HOOK_CODE, on_c, begin=a, end=a)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print('A9 ins=%d ticks=%d' % (cpu.ins, cpu.timer_ticks))
print('')
print('%-18s %-11s %8s  %s' % ('地址', '层级', '次数', '首次'))
for a, n in WATCH:
    f = first.get(n)
    print('0x%08X  %-11s %8d  %s' % (a, n, hits.get(n, 0), ('ins=%d t=%d' % f) if f else ''))
