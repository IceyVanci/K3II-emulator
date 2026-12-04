# -*- coding: utf-8 -*-
# T-12：给 66 个任务类做「外设指纹」：看每个类的主方法（vtable[2]，可能要先剥 this 调整 thunk）
#       是否（直接或经 1 层）引用到 按键GPIO / USIO / DPU / EXIU / 第二核邮箱。
import sys, os, bisect, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(img)
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
def rd(a): return int.from_bytes(img[a-BASE:a-BASE+4], 'little')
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
RANGES = {'按键GPIO': (0xD0002000, 0xD0003000), 'USIO': (0x30080000, 0x30081FFF),
          'DPU': (0x20800000, 0x20830000), 'EXIU': (0xFFF60000, 0xFFF70000),
          '邮箱': (0xC0000000, 0xC0010000), 'LV': (0x22000000, 0x23000000)}
hits = collections.defaultdict(lambda: collections.Counter())   # range -> func -> n
for o in range(0, N-4, 4):
    w = int.from_bytes(img[o:o+4], 'little')
    if (w & 0x0F7F0000) != 0x051F0000: continue
    a = BASE + o
    imm = w & 0xFFF
    tgt = a + 8 + (imm if (w >> 23) & 1 else -imm)
    if not (BASE <= tgt < BASE + N) or tgt % 4: continue
    v = rd(tgt)
    for name, (lo, hi) in RANGES.items():
        if lo <= v < hi:
            f = encl(a)
            if f: hits[name][f] += 1
for name in RANGES:
    print('%-10s 直接引用的函数 %d 个: %s' % (name, len(hits[name]),
          ' '.join('0x%08X(%d)' % (f, n) for f, n in hits[name].most_common(8))))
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
def resolve(a, depth=0):
    # 剥 this 调整 thunk：sub r0,r0,#N ; b/bl <target>
    if depth > 3: return a
    if not (IMG_LO <= a < IMG_HI) or a % 4: return a
    w0 = rd(a)
    if (w0 & 0xFFFFF000) == 0xE2400000:      # sub r0,r0,#imm
        w1 = rd(a + 4)
        if (w1 & 0xFF000000) == 0xEA000000 or (w1 & 0x0F000000) == 0x0B000000:
            t = (a + 8 + (sxt(w1 & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
            return resolve(t, depth + 1)
    return a
classes = {}
for slot in range(96):
    t = TB + slot * ST
    if u8(t + 0x3B) <= 0: continue
    obj = u32(t + 0x0C)
    if not (0x40000000 <= (obj or 0) < 0x40C00000): continue
    vt = u32(obj)
    if not (vt and IMG_LO <= vt < IMG_HI): continue
    runptr = u32(vt + 8)
    classes.setdefault(vt, {'slots': [], 'run': runptr})
    classes[vt]['slots'].append(slot)
print('任务类 %d 个；下面列出主方法（剥掉 thunk 后）能对上外设指纹的：' % len(classes))
found = False
for vt, info in sorted(classes.items()):
    real = resolve(info['run'] or 0)
    tags = []
    for name in RANGES:
        if real in hits[name]: tags.append('%s×%d' % (name, hits[name][real]))
    if tags:
        found = True
        print('   vtable=0x%08X  槽%s  run=0x%08X -> 0x%08X  %s'
              % (vt, str(info['slots'][:5]), info['run'] or 0, real, ' '.join(tags)))
if not found: print('   （一个都没有）')
