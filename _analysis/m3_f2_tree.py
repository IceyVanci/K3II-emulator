# -*- coding: utf-8 -*-
# M3-F2: dynamic call tree in the window where the display objects are created.
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
DATA = img
BASE = 0x02000000
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
IN_LO, IN_HI = 2_600_000, 2_740_000
edges = collections.Counter()
order = []
def on_c(u, address, size, user):
    if not (IN_LO <= cpu.ins <= IN_HI): return
    off = address - BASE
    if not (0 <= off <= len(DATA) - 4): return
    w = int.from_bytes(DATA[off:off+4], 'little')
    if (w & 0x0F000000) != 0x0B000000: return
    tgt = (address + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    edges[(address, tgt)] += 1
    if len(order) < 300:
        order.append((cpu.ins, address, tgt))
cpu.mu.hook_add(UC_HOOK_CODE, on_c, begin=0x02000000, end=0x0300EFFF)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=IN_HI + 1000)
print('BL edges in window: %d' % len(edges))
key = [(a, t) for (a, t) in edges if 0x0212A440 <= t <= 0x0212A460]
print('calls into the object-create routine:')
for a, t in key:
    print('   0x%08X -> 0x%08X  x%d' % (a, t, edges[(a, t)]))
print('')
print('first 80 BL edges (ins, site, target):')
for ins, a, t in order[:80]:
    print('   ins=%-11d 0x%08X -> 0x%08X' % (ins, a, t))
