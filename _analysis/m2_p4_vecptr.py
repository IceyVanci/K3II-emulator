# -*- coding: utf-8 -*-
# M2-P4：SVC 向量 0x08 = ldr pc,[pc,#0x18] -> 读 [0x28]。它到底指向哪里？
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
core.run(max_ins=60_000, timeout_s=8.0)
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a, 4)), 'little')
    except Exception: return None
print('向量区 0x00-0x40：')
for a in range(0, 0x40, 4):
    print('   [0x%02X] = 0x%08X' % (a, u32(a) or 0))
print('')
print('SVC 向量 0x08 是 0x%08X -> 指向 [0x28] = 0x%08X' % (u32(8) or 0, u32(0x28) or 0))
print('IRQ 向量 0x18 是 0x%08X -> 指向 [0x1C+8+0x14=0x30] = 0x%08X' % (u32(0x18) or 0, u32(0x30) or 0))
