# -*- coding: utf-8 -*-
# T-11：从 67 个任务类的 vtable 入口做 4 层可达性，看哪个类能走到那 7 个 DPU 函数。
import sys, os, bisect, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(img)
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
callees = collections.defaultdict(set)
alltgt = set()
for o in range(0, N-4, 4):
    w = int.from_bytes(img[o:o+4], 'little')
    if (w & 0x0F000000) != 0x0B000000: continue
    site = BASE + o
    tgt = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N:
        alltgt.add(tgt)
funcs = sorted(alltgt)
def encl(s):
    i = bisect.bisect_right(funcs, s) - 1
    return funcs[i] if i >= 0 else None
for o in range(0, N-4, 4):
    w = int.from_bytes(img[o:o+4], 'little')
    if (w & 0x0F000000) != 0x0B000000: continue
    site = BASE + o
    tgt = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N:
        f = encl(site)
        if f: callees[f].add(tgt)
DPU = [0x024F34A4, 0x024F41A8, 0x024F2FB0, 0x024F4D14, 0x024F3C20, 0x024F4050, 0x02810A88]
dpuset = set(DPU)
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
classes = {}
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
        ents.append(v)
    classes.setdefault(vt, []).append((slot, ents))
print('任务类 %d 个' % len(classes))
found = []
for vt, items in sorted(classes.items()):
    slots = [s for s, _ in items]
    ents = items[0][1]
    seen = set(ents); frontier = set(ents); path = {}
    hit = None
    for depth in range(1, 5):
        nxt = set()
        for f in frontier:
            for g in callees.get(f, ()):
                if g in seen: continue
                seen.add(g); nxt.add(g); path[g] = f
                if g in dpuset: hit = (g, depth); break
            if hit: break
        if hit: break
        frontier = nxt
    if hit:
        found.append((vt, slots, hit))
print('')
print('== 4 层内能走到 DPU 函数的任务类 ==')
if not found: print('   一个都没有')
for vt, slots, (g, d) in found:
    print('   vtable=0x%08X  槽 %s  在 %d 层内到 0x%08X' % (vt, slots[:6], d, g))
