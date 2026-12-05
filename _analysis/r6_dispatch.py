# -*- coding: utf-8 -*-
# R6：TCB+0x40 的“派发对象”两种：0x02153580（表A任务）/ 0x021535A0（表B任务）。看它们是什么。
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
    except Exception: return -1
for base, label in ((0x02153580, '表A 任务的派发对象'), (0x021535A0, '表B 任务的派发对象')):
    print('== %s 0x%08X ==' % (label, base))
    for k in range(0, 0x20, 4):
        print('   +0x%02X = 0x%08X' % (k, u32(base + k)))
    print('')
# 谁引用这两个字面量
import collections, bisect
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(data)
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
callers = collections.defaultdict(set)
for o in range(0, N-4, 4):
    w = int.from_bytes(data[o:o+4], 'little')
    if (w & 0x0F000000) != 0x0B000000: continue
    site = BASE + o
    tgt = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N: callers[tgt].add(site)
funcs = sorted(callers)
def encl(s):
    i = bisect.bisect_right(funcs, s) - 1
    return funcs[i] if i >= 0 else None
def ldr_refs(addr):
    out = []
    for k in range(1, 900):
        a = addr - k * 4
        if a < BASE: break
        w = int.from_bytes(data[a-BASE:a-BASE+4], 'little')
        if (w & 0x0F7F0000) != 0x051F0000: continue
        imm = w & 0xFFF
        tgt = a + 8 + (imm if (w >> 23) & 1 else -imm)
        if tgt == addr: out.append(a)
    return out
for val in (0x02153580, 0x021535A0):
    occ = []
    pat = struct.pack('<I', val)
    i = data.find(pat)
    while i != -1:
        if i % 4 == 0: occ.append(BASE + i)
        i = data.find(pat, i + 1)
    print('0x%08X 作为字面量出现 %d 处' % (val, len(occ)))
    for a in occ[:6]:
        for site in ldr_refs(a)[:3]:
            print('   池 0x%08X <- 指令 0x%08X 属于 0x%08X' % (a, site, encl(site) or -1))
    print('')
