# -*- coding: utf-8 -*-
# M3-J1: what is in the C-Core's 0x01000000 segment? thunks or real code?
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
uc = core.uc
def dump(tag):
    print('%s:' % tag)
    for a in (0x010026D8, 0x010026DC, 0x01000000, 0x01000004):
        try:
            b = bytes(uc.mem_read(a, 4))
            print('   0x%08X = %s  word=0x%08X' % (a, b.hex(), int.from_bytes(b, 'little')))
        except Exception as e:
            print('   0x%08X unreadable (%s)' % (a, e))
dump('right after reset')
core.run(max_ins=420_000, timeout_s=30.0)
dump('after 420k')
