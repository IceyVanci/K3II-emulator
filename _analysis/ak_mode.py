# -*- coding: utf-8 -*-
# AK：模式子对象 0x40BBDC20 + getter 0x02834300 —— 找“高度”字段与它的写入者。
import sys, os, gc
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print('== getter 0x028342F8 / 0x02834300 / 0x02834328 ==')
for a in (0x028342F8, 0x02834300, 0x02834328):
    off = a - BASE
    for ins in md.disasm(data[off:off + 12], a):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
    print('')
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return -1
for base in (0x40BBDC20, 0x40BBDC20 - 0x10):
    print('对象 0x%08X 的字段：' % base)
    for off in range(0, 0x30, 4):
        print('   +0x%02X = 0x%08X' % (off, u32(base + off)))
    print('')
