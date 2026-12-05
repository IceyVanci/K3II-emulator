# -*- coding: utf-8 -*-
# M3-D3: is the code around 0x02152038 patched at runtime?
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
cpu._stop_reason = ''
def dump(mu, tag):
    print('%s:' % tag)
    for a in (0x02152028, 0x0215202C, 0x02152030, 0x02152034, 0x02152038, 0x0215203C):
        try: w = int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
        except Exception: w = None
        print('   0x%08X = 0x%08X' % (a, w if w is not None else 0))
dump(cpu.mu, 'before run')
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
dump(cpu.mu, 'after 1.15e9')
