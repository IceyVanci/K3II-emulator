# -*- coding: utf-8 -*-
# M3-H1: capture LR at the moment the display objects are created.
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
WANT = {0x40A02510: 'id105', 0x40A02530: 'id106', 0x40A02550: 'id107'}
rec = []
def on_w(u, access, address, size, value, user):
    if address not in WANT: return
    sp = u.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF
    words = []
    for i in range(10):
        try:
            words.append(int.from_bytes(bytes(u.mem_read((sp + 4 * i) & 0xFFFFFFFF, 4)), 'little'))
        except Exception:
            words.append(None)
    rec.append((WANT[address], cpu.ins, value & 0xFFFFFFFF,
                u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
                u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF, sp, words))
for a in WANT:
    cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=a, end=a + 3)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=2_800_000)
print('captured %d creation id-writes' % len(rec))
for tag, ins, val, pc, lr, sp, words in rec:
    print('  %-6s ins=%-9d id=0x%X pc=0x%08X lr=0x%08X sp=0x%08X' % (tag, ins, val, pc, lr, sp))
    print('         stack: %s' % ['0x%08X' % w if w is not None else 'n/a' for w in words])
