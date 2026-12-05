# -*- coding: utf-8 -*-
# M3-F3: exactly which sites call the object-create routine 0x0212A448?
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
CRE = 0x0212A448
hits = collections.Counter()
seq = []
def on_c(u, address, size, user):
    off = address - BASE
    if not (0 <= off <= len(img) - 4): return
    w = int.from_bytes(img[off:off+4], 'little')
    if (w & 0x0F000000) != 0x0B000000: return
    tgt = (address + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if tgt == CRE:
        hits[address] += 1
        if len(seq) < 20: seq.append((cpu.ins, address))
cpu.mu.hook_add(UC_HOOK_CODE, on_c, begin=0x02000000, end=0x0300EFFF)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=2_800_000)
print('sites calling 0x0212A448: %s' % dict((('0x%08X' % k), v) for k, v in hits.items()))
print('sequence: %s' % [(i, '0x%08X' % a) for i, a in seq])
