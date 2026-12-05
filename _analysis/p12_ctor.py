# -*- coding: utf-8 -*-
# P12：构造函数 0x02751F** 在干什么？邻居对象 0x40B627D0 / 0x40B62868 是什么？
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dump(lo, n, label):
    print('=' * 70); print('%s 0x%08X' % (label, lo)); print('=' * 70)
    off = lo - BASE
    for ins in md.disasm(data[off:off + 4 * n], lo):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
    print('')
dump(0x02751ED0, 32, '槽67 上下文对象构造段（写 +0x10/+0x14/+0x18 的地方）')
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
for name, a in (('邻对象 +0x14', 0x40B627D0), ('邻对象 +0x18', 0x40B62868)):
    print('%s = 0x%08X' % (name, a))
    for off in range(0, 0x18, 4):
        print('   +0x%02X = 0x%08X%s' % (off, u32(a + off) or 0,
              '  <- vtable' if off == 0 else ''))
    vt = u32(a)
    if vt and 0x02000000 <= vt < 0x03010000:
        print('   它的 vtable 前 4 项: %s' % ['0x%08X' % (u32(vt + k) or 0) for k in (0, 4, 8, 12)])
    print('')
