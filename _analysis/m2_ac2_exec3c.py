# -*- coding: utf-8 -*-
# M2-AC2: can the C-Core actually execute at 0x3C? (direct probe after the run)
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
core.run(max_ins=420_000, timeout_s=30.0)
print('bytes at 0x30-0x50: %s' % bytes(uc.mem_read(0x30, 0x20)).hex())
print('regions covering 0x3C:')
for lo, hi, perm in uc.mem_regions():
    if lo <= 0x3C <= hi:
        print('   0x%08X-0x%08X perm=%d' % (lo, hi, perm))
print('mapping detail: %s' % (uc.mem_regions()[:3],))
uc.reg_write(14, 0x100) 
try:
    uc.emu_start(0x3C, 0, count=1)
    print('emu_start(0x3C) ok; pc now = 0x%08X' % uc.reg_read(15))
except Exception as e:
    print('emu_start(0x3C) failed: %s' % e)
