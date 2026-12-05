# -*- coding: utf-8 -*-
# S2-A：找「bl 某工厂; 紧接着 str r0,[rX,#0x18]」这种模式 —— 也就是“把新建的子对象存到 +0x18”。
import sys, os, bisect, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(data)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
def is_bl(w): return (w & 0x0F000000) == 0x0B000000
def is_str_off(w, off):
    # str rD,[rN,#imm]  (P=1,U=1,W=0,L=0,I=1)  -> 0xE5800000 family
    if (w & 0x0FE00000) != 0x05800000: return False
    return (w & 0xFFF) == off
hits = []
for o in range(0, N - 16, 4):
    w = int.from_bytes(data[o:o+4], 'little')
    if not is_bl(w): continue
    site = BASE + o
    tgt = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if not (BASE <= tgt < BASE + N): continue
    w1 = int.from_bytes(data[o+4:o+8], 'little')
    w2 = int.from_bytes(data[o+8:o+12], 'little')
    if is_str_off(w1, 0x18) or is_str_off(w2, 0x18):
        hits.append((site, tgt))
callers = collections.defaultdict(set)
for o in range(0, N-4, 4):
    w = int.from_bytes(data[o:o+4], 'little')
    if not is_bl(w): continue
    site = BASE + o
    t = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if BASE <= t < BASE + N: callers[t].add(site)
funcs = sorted(callers)
def encl(s):
    i = bisect.bisect_right(funcs, s) - 1
    return funcs[i] if i >= 0 else None
print('「bl 工厂; 然后 str r0,[rX,#0x18]」共 %d 处：' % len(hits))
for site, tgt in hits[:40]:
    print('   站点 0x%08X  bl 0x%08X（工厂），所在函数 0x%08X' % (site, tgt, encl(site) or -1))
print('')
tgtcnt = collections.Counter(t for _, t in hits)
print('被这样用来产出 +0x18 子对象的工厂（前 10）：')
for t, n in tgtcnt.most_common(10):
    print('   0x%08X  %d 处' % (t, n))
