# -*- coding: utf-8 -*-
# T-9：TCB+0x0C 指向的是 C++ 对象（+0x00 是 vtable 指针）。
#      把每个任务的 vtable 前几项打出来，看能不能认出「显示/UI」任务。
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu
BASE = 0x02000000
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
def i32(a):
    v = u32(a)
    return None if v is None else (v - (1 << 32) if v & 0x80000000 else v)
def u8(a):
    try: return bytes(mu.mem_read(a, 1))[0]
    except Exception: return -1
TB, ST = 0x409F8008, 0xF0
IMG_LO, IMG_HI = 0x02000000, 0x03010000
rows = []
for slot in range(96):
    t = TB + slot * ST
    if u8(t + 0x3B) <= 0: continue
    obj = u32(t + 0x0C)
    if not (0x40000000 <= (obj or 0) < 0x40C00000): continue
    vt = u32(obj)
    entries = []
    if vt and IMG_LO <= vt < IMG_HI:
        for k in range(0, 0x30, 4):
            v = u32(vt + k)
            if v is None or v == 0: break
            entries.append(v)
    rows.append((slot, obj, vt, entries))
print('槽  对象        vtable     前 8 项')
for slot, obj, vt, entries in rows:
    print('%2d  0x%08X  0x%08X  %s' % (slot, obj, vt or 0, ' '.join('0x%08X' % e for e in entries[:8])))
print('')
vs = collections.Counter(r[2] for r in rows)
print('不同 vtable %d 个（共 %d 行）' % (len(vs), len(rows)))
