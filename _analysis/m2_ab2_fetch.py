# -*- coding: utf-8 -*-
# M2-AB2: is 0x3C fetchable in the C-Core after the run?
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
print('before run, bytes 0x00-0x4F:')
try:
    print('   ' + bytes(uc.mem_read(0x00, 0x50)).hex())
except Exception as e:
    print('   read failed: %s' % e)
core.run(max_ins=420_000, timeout_s=30.0)
print('mem_regions covering 0x3C:')
for lo, hi, perm in uc.mem_regions():
    if lo <= 0x3C <= hi:
        print('   region 0x%08X-0x%08X perm=%d' % (lo, hi, perm))
print('after run, bytes 0x00-0x4F:')
try:
    print('   ' + bytes(uc.mem_read(0x00, 0x50)).hex())
except Exception as e:
    print('   read failed: %s' % e)
