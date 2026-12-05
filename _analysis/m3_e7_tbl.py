# -*- coding: utf-8 -*-
# M3-E7: read the dispatch table entry and locate the caller function start.
import sys, os, bisect, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(data)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def img32(a):
    off = a - BASE
    if 0 <= off <= N - 4: return int.from_bytes(data[off:off+4], 'little')
    return None
tbl = 0x0214377C + 0x388
print('dispatch table at 0x%08X' % tbl)
for k in range(4):
    v = img32(tbl + k * 4)
    print('   [%d] = 0x%08X' % (k, v or 0))
print('')
print('== 0x021436E0-0x02143744 (find the function start) ==')
off = 0x021436E0 - BASE
for ins in md.disasm(data[off:off + 0x68], 0x021436E0):
    print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
