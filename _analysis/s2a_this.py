# -*- coding: utf-8 -*-
# S2-a：0x40BBDBB0（那个方法的 this）到底是不是 0x40BBDBB8 这个对象的一部分？
import sys, os, bisect, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
print('内存 0x40BBDBA0 .. 0x40BBDC00：')
for a in range(0x40BBDBA0, 0x40BBDC00, 4):
    v = u32(a)
    tag = ''
    if a == 0x40BBDBB0: tag = '  <<< 那个方法的 r4(this)'
    if a == 0x40BBDBB8: tag = '  <<< TCB+0x0C 指向的对象（vtable 在这）'
    print('   0x%08X = 0x%08X%s' % (a, v if v is not None else 0, tag))
print('')
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
N = len(data)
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
f = encl(0x02753048)
print('包含 0x02753048 的函数入口（启发式）= 0x%08X' % (f or -1))
if f:
    off = f - BASE
    print('该函数开头 20 条：')
    n = 0
    for ins in md.disasm(data[off:off + 0x60], f):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str)); n += 1
        if n >= 20: break
    print('')
    print('该函数被谁调用：')
    for c in sorted(callers.get(f, []))[:8]:
        print('   站点 0x%08X 属于 0x%08X' % (c, encl(c) or -1))
    if not callers.get(f): print('   （没有直接 bl 调用者，可能经函数指针）')
