# -*- coding: utf-8 -*-
# T-10：67 个任务类里，哪个类的方法直接碰 DPU（0x20800000-0x2082FFFF）？
#   做法：静态找所有「ldr rX,[pc,#imm] 且池字落在 0x2080xxxx」的指令，
#         映射到所在函数，再看哪些类的 vtable 项就是这些函数。
import sys, os, bisect, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(img)
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
callers = collections.defaultdict(set)
for o in range(0, N-4, 4):
    w = int.from_bytes(img[o:o+4], 'little')
    if (w & 0x0F000000) != 0x0B000000: continue
    site = BASE + o
    tgt = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N: callers[tgt].add(site)
funcs = sorted(callers)
def encl(s):
    i = bisect.bisect_right(funcs, s) - 1
    return funcs[i] if i >= 0 else None
def rd(a): return int.from_bytes(img[a-BASE:a-BASE+4], 'little')
dpu_funcs = collections.Counter()
for o in range(0, N-4, 4):
    w = int.from_bytes(img[o:o+4], 'little')
    if (w & 0x0F7F0000) != 0x051F0000: continue
    a = BASE + o
    imm = w & 0xFFF
    tgt = a + 8 + (imm if (w >> 23) & 1 else -imm)
    if not (BASE <= tgt < BASE + N): continue
    if tgt % 4: continue
    v = rd(tgt)
    if 0x20800000 <= v < 0x20830000:
        f = encl(a)
        if f: dpu_funcs[f] += 1
print('直接引用 DPU 寄存器的函数 %d 个：' % len(dpu_funcs))
for f, n in dpu_funcs.most_common(20):
    print('   0x%08X  %d 处' % (f, n))
print('')
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
def u8(a):
    try: return bytes(mu.mem_read(a, 1))[0]
    except Exception: return -1
TB, ST = 0x409F8008, 0xF0
IMG_LO, IMG_HI = 0x02000000, 0x03010000
hit_slots = []
for slot in range(96):
    t = TB + slot * ST
    if u8(t + 0x3B) <= 0: continue
    obj = u32(t + 0x0C)
    if not (0x40000000 <= (obj or 0) < 0x40C00000): continue
    vt = u32(obj)
    if not (vt and IMG_LO <= vt < IMG_HI): continue
    ents = []
    for k in range(0, 0x40, 4):
        v = u32(vt + k)
        if v is None or v == 0 or v > 0xFFFFFFF0: break
        ents.append((k, v))
    for k, v in ents:
        if v in dpu_funcs:
            hit_slots.append((slot, vt, k, v))
print('== 哪些任务类的方法直接碰 DPU ==')
if not hit_slots: print('   （没有）')
for slot, vt, k, v in hit_slots:
    print('   槽 %2d  vtable=0x%08X  [+0x%02X]=0x%08X  （该类有 %d 处 DPU 引用）' % (slot, vt, k, v, dpu_funcs[v]))
