# -*- coding: utf-8 -*-
# S1-e：把「能（静态）到达 event_set 的函数」与「稳态里真正执行过的代码」求交。
#   交集为空 => 没有任何被执行过的代码能发事件；非空 => 找到了“本该发而没发”的位置。
import sys, os, bisect, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(data)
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
SEEDS = [0x0212A6E0, 0x0214D2D8, 0x0214E030, 0x02150F60, 0x02150F78, 0x02150FF0]
reach = set(SEEDS)
frontier = set(SEEDS)
for depth in range(6):
    nxt = set()
    for f in frontier:
        for c in callers.get(f, []):
            e = encl(c)
            if e and e not in reach:
                reach.add(e); nxt.add(e)
    frontier = nxt
    if not frontier: break
print('静态可（6 层内）到达 event_set 的函数：%d 个' % len(reach))
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu; cpu.timer_enable = True
hit = collections.Counter(); first = {}
def on_c(u, address, size, user):
    if address in reach:
        hit[address] += 1
        if address not in first: first[address] = (cpu.ins, cpu.timer_ticks)
mu.hook_add(UC_HOOK_CODE, on_c, begin=0, end=0xFFFFFFFF)
cpu._stop_reason = ''
cpu.resume(cpu.ins + 2_000_000)
print('稳态 200 万条里，这些函数被执行的次数：')
if not hit:
    print('   （0 个 —— 没有任何被执行过的代码能到达 event_set）')
for a, n in hit.most_common(20):
    print('   0x%08X  %d 次  首次 ins=%d t=%d' % (a, n, first[a][0], first[a][1]))
