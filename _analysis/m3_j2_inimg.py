# -*- coding: utf-8 -*-
# M3-J2: is the C-Core's copied code present in the image (ROM)?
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
core.run(max_ins=420_000, timeout_s=30.0)
blob = bytes(uc.mem_read(0x010026D8, 0x40))
print('C-Core code at 0x010026D8 (first 0x40 bytes): %s' % blob[:16].hex())
pos = img.find(blob[:16])
print('same 16 bytes in image at: %s' % (('0x%08X' % (0x02000000 + pos)) if pos >= 0 else 'not found'))
if pos >= 0:
    print('   image offset 0x%X' % pos)
big = blob[:32]
pos2 = img.find(big)
print('same 32 bytes in image at: %s' % (('0x%08X' % (0x02000000 + pos2)) if pos2 >= 0 else 'not found'))
