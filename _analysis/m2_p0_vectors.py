# -*- coding: utf-8 -*-
# M2-P0：C-Core 自己的向量表（它启动早期写到了 0x0）到底放了什么？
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
uc = core.uc
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a, 4)), 'little')
    except Exception: return None
print('复位后 0x0 起的 8 个字（向量表）：')
names = ['Reset', 'Undef', 'SVC', 'PrefAbort', 'DataAbort', 'Reserved', 'IRQ', 'FIQ']
for i, nm in enumerate(names):
    print('   0x%02X %-10s = 0x%08X' % (i * 4, nm, u32(i * 4) or 0))
