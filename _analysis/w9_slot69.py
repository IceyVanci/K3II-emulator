# -*- coding: utf-8 -*-
# W-9：槽 69 是 5 个被派发过的任务里唯一没解释过的。看它在等什么、run 在做什么。
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu
BASE = 0x02000000
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
TB, ST = 0x409F8008, 0xF0
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for slot in (69, 73, 18, 19, 0):
    t = TB + slot * ST
    obj = u32(t + 0x0C)
    wait = u32(t + 0x4C); mask = u32(t + 0x54); mode = u32(t + 0x58)
    vt = u32(obj) if obj and 0x40000000 <= obj < 0x40C00000 else None
    run = u32(vt + 8) if vt else None
    print('槽 %2d  obj=0x%08X  vtable=0x%08X  run=0x%08X' % (slot, obj or 0, vt or 0, run or 0))
    print('       等待对象=0x%08X 掩码=0x%08X 模式=0x%08X  状态=%s'
          % (wait or 0, mask or 0, mode or 0,
             bytes(mu.mem_read(t + 0x3B, 1))[0]))
    if wait and 0x40000000 <= wait < 0x40C00000:
        print('       等待对象内容: +0x00=0x%08X +0x04=0x%08X +0x08=0x%08X +0x10=0x%08X +0x1C=0x%08X'
              % tuple((u32(wait + k) or 0) for k in (0, 4, 8, 0x10, 0x1C)))
    if run and 0x02000000 <= run < 0x03010000:
        off = run - BASE
        n = 0
        print('       run 方法开头:')
        for ins in md.disasm(img[off:off+0x50], run):
            print('         0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str)); n += 1
            if n >= 12: break
    print('')
