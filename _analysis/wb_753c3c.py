# -*- coding: utf-8 -*-
# W-11：0x02753C3C 是个“返回模式/状态”的小函数：
#   * A9 的释放第二核例程 0x022EC3A4 里 cmp r0,#0xF 用它决定要不要置 GPIO 位；
#   * 槽 18 的周期任务 0x0251C8A0 也用它。
#   实测它返回 0。它到底读什么？
import sys, os, bisect, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(data)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dump(a, n, label):
    print('=' * 72); print('%s 0x%08X' % (label, a)); print('=' * 72)
    off = a - BASE
    cnt = 0
    for ins in md.disasm(data[off:off+4*n], a):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str)); cnt += 1
    if cnt == 0: print('   （数据）')
    print('')
dump(0x02753C3C, 24, '0x02753C3C 开头')
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
callers = collections.defaultdict(set)
for o in range(0, N-4, 4):
    w = int.from_bytes(data[o:o+4], 'little')
    if (w & 0x0F000000) != 0x0B000000: continue
    site = BASE + o
    tgt = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N: callers[tgt].add(site)
print('== 0x02753C3C 被谁调用（直接 bl）==')
for c in sorted(callers.get(0x02753C3C, [])):
    print('   0x%08X' % c)
print('   共 %d 处' % len(callers.get(0x02753C3C, [])))
