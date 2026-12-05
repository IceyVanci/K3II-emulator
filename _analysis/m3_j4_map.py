# -*- coding: utf-8 -*-
# M3-J4: pin the C-Core blob mapping (image <-> 0x01000000 segment).
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
uc = core.uc
core.run(max_ins=420_000, timeout_s=30.0)
delta = 0x020DAF38 - 0x010026D8
print('inferred delta (image - ccore) = 0x%X' % delta)
for ccore, tag in ((0x01000000, 'seg base'), (0x01002400, 'per note'), (0x010026D8, 'keypad fn')):
    ia = ccore + delta
    try:
        cb = bytes(uc.mem_read(ccore, 16))
    except Exception:
        cb = None
    ib = img[ia - BASE: ia - BASE + 16]
    print('%s: ccore 0x%08X -> image 0x%08X' % (tag, ccore, ia))
    print('    ccore: %s' % (cb.hex() if cb else 'unreadable'))
    print('    image: %s  %s' % (ib.hex(), 'MATCH' if cb == ib else 'differ'))
