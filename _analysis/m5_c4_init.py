# -*- coding: utf-8 -*-
# M5-C4：谁读 pump 结构地址（slot 0x024F5054）？找初始化/设置函数
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(a0,a1):
    for i in md.disasm(img[a0-BASE:a1-BASE], a0):
        yield i
print('=== 找读 0x024F5054 的 ldr（literal load）===')
TARGET = 0x024F5054
hits = []
for i in dis(0x024F4D00, 0x024F5300):
    if i.mnemonic == 'ldr' and '[pc' in i.op_str:
        try:
            imm = i.op_str.split('#')[-1].rstrip(']')
            off = int(imm, 0)
        except Exception:
            continue
        tgt = (i.address + 8 + off) & 0xFFFFFFFF
        if tgt == TARGET: hits.append(i.address)
print('命中 %d: %s' % (len(hits), ' '.join('%08X'%h for h in hits)))
print()
print('=== 0x024F5100..0x024F5300 反汇编 ===')
for i in dis(0x024F5100, 0x024F5300):
    print('  %08X  %-8s %s' % (i.address, i.mnemonic, i.op_str))
