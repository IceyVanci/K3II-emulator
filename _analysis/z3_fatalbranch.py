# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print('== 0x024F4260-0x024F42E0 ==')
off = 0x024F4260 - BASE
for ins in md.disasm(data[off:off + 0x80], 0x024F4260):
    mk = ''
    if ins.address == 0x024F429C: mk = '   <<< 致命分支（blo -> 错误出口）'
    if ins.address == 0x024F427C: mk = '   <<< 在这里读了一个全局'
    print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, mk))
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return -1
print('')
print('全局 0x4041E8D0 附近的内容：')
for a in range(0x4041E8C0, 0x4041E900, 4):
    print('   0x%08X = 0x%08X' % (a, u32(a)))
