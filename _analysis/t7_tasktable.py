# -*- coding: utf-8 -*-
# 任务表：TCB+0x0C 指向 DRAM 里的任务描述符，描述符 +0x00 是任务体入口。
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu
TB, ST = 0x409F8008, 0xF0
IMG_LO, IMG_HI = 0x02000000, 0x03010000
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
def u8(a):
    try: return bytes(mu.mem_read(a, 1))[0]
    except Exception: return -1
rows = []
for slot in range(96):
    t = TB + slot * ST
    st = u8(t + 0x3B)
    if st <= 0: continue
    d = u32(t + 0x0C)
    if not (0x40000000 <= (d or 0) < 0x40C00000):
        rows.append((slot, st, d, None, None, None, None, None)); continue
    body = u32(d + 0x00) or 0
    ok = IMG_LO <= body < IMG_HI
    rows.append((slot, st, d, body if ok else None, u32(d + 0x04), u32(d + 0x08), u32(d + 0x0C), u32(d + 0x10)))
print('槽 状态 描述符      任务体入口   ID   优先级 栈大小   第二指针')
good = 0
for slot, st, d, body, tid, prio, ssz, p2 in rows:
    if body is None:
        print('%2d  %3d  0x%08X  <描述符里没有镜像地址>  d=%s' % (slot, st, d or 0, '0x%08X' % (d or 0)))
        continue
    good += 1
    print('%2d  %3d  0x%08X  0x%08X  %3d  %3d  0x%05X  0x%08X' % (slot, st, d, body, tid or 0, prio or 0, ssz or 0, p2 or 0))
print('')
print('共 %d 个槽有 TCB，其中 %d 个拿到了任务体入口（%.0f%%）' % (len(rows), good, 100.0*good/len(rows)))
import collections
c = collections.Counter(r[3] for r in rows if r[3])
print('不同任务体 %d 个；重复最多的：' % len(c))
for b, n in c.most_common(8):
    print('   0x%08X  %d 个槽' % (b, n))
