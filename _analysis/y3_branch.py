# -*- coding: utf-8 -*-
# Y3：在 0x024F41A8 这个函数里，哪些分支会越过层上传调用点 0x024F48EC？
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
LO, HI = 0x024F41A8, 0x024F52A0
off = LO - BASE
hits = []
for ins in md.disasm(data[off:off + (HI - LO)], LO):
    if not ins.mnemonic.startswith('b'): continue
    # 取分支目标（capstone 的 op_str 形如 #0x24f4b40）
    op = ins.op_str.strip()
    if not op.startswith('#'): continue
    try: tgt = int(op[1:], 16)
    except Exception: continue
    if 0x024F48F0 <= tgt <= 0x024F4B80 or 0x024F4408 <= tgt <= 0x024F4414:
        hits.append((ins.address, ins.mnemonic, tgt))
print('会越过 0x024F48EC（或直接退出）的分支共 %d 条：' % len(hits))
for a, m, t in hits:
    print('   0x%08X  %-8s -> 0x%08X' % (a, m, t))
print('')
print('这些分支所在位置的上下文（前 6 条前 3 行）：')
for a, m, t in hits[:6]:
    lo2 = a - 12
    print('   --- 0x%08X -> 0x%08X ---' % (a, t))
    off2 = lo2 - BASE
    for ins in md.disasm(data[off2:off2 + 24], lo2):
        mk = '  <<<' if ins.address == a else ''
        print('      0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, mk))
