# -*- coding: utf-8 -*-
# M3-G5: what is stored at the registry payloads for ids 105/106/107?
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
for tag, base in (('id105', 0x40B1F2E8), ('id106', 0x40B1F330), ('id107', 0x40B1F378)):
    print('%s payload 0x%08X:' % (tag, base))
    for off in range(0, 0x20, 4):
        v = u32(base + off)
        print('   +0x%02X = 0x%08X' % (off, v if v is not None else 0))
    print('')
print('registry base 0x40457328 header:')
for off in range(0, 0x10, 4):
    print('   +0x%02X = 0x%08X' % (off, u32(0x40457328 + off) or 0))
