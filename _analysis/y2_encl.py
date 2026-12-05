# -*- coding: utf-8 -*-
# Y2：0x024F4B50 属于哪个函数？它和 0x024F41A8 是同一个函数吗？
import sys, os, bisect, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(data)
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
for probe in (0x024F41A8, 0x024F4B50, 0x024F4408, 0x024F48EC, 0x024F4D14):
    print('0x%08X -> encl = 0x%08X' % (probe, encl(probe) or -1))
print('')
print('0x024F4408 附近的指令：')
off = 0x024F4400 - BASE
for ins in md.disasm(data[off:off+0x40], 0x024F4400):
    mk = '   <<<' if ins.address == 0x024F4408 else ''
    print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, mk))
print('')
print('0x024F4D14 的调用者：', ['0x%08X' % c for c in sorted(callers.get(0x024F4D14, []))])
print('0x024F41A8 的调用者：', ['0x%08X' % c for c in sorted(callers.get(0x024F41A8, []))])
