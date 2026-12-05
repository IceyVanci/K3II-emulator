# -*- coding: utf-8 -*-
# X1：上传驱动 0x024F41A8 的 r5 是什么？它用 [r5+0x10] / [r5+0xc] 做守卫。
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dump(lo, n, label):
    print('== %s 0x%08X ==' % (label, lo))
    off = lo - BASE
    for ins in md.disasm(data[off:off + 4 * n], lo):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
    print('')
dump(0x024F41A8, 30, '上传驱动开头')
dump(0x024F34A4, 24, '另一个直引 DPU 的函数（对照）')
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return -1
print('驱动 ctx 0x4041E878 的字段（检查点态）：')
for off in range(0, 0x30, 4):
    print('   +0x%02X = 0x%08X' % (off, u32(0x4041E878 + off)))
