# -*- coding: utf-8 -*-
# M2-AA2: catch the FIRST dispatcher entry with lr==0x3C and dump what came before.
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1)
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True)
cpu.timer_enable = True; cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
uc = core.uc
ring = collections.deque(maxlen=80)
hit = {'v': False, 'snap': None}
def on_c(u, address, size, user):
    lr = u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF
    ring.append((address, lr,
                 u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF,
                 u.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF,
                 u.reg_read(UC_ARM_REG_R0) & 0xFFFFFFFF))
    if address == 0x020B4EC4 and lr == 0x3C and not hit['v']:
        hit['v'] = True
        hit['snap'] = list(ring)
        u.emu_stop()
uc.hook_add(UC_HOOK_CODE, on_c, begin=0x00000000, end=0xFFFFFFFF)
total = 0
for _ in range(100):
    r = core.run(max_ins=10_000, timeout_s=8.0)
    total += 10_000
    if hit['v']: break
    if r['reason'] != 'count':
        print('stopped reason=%s pc=0x%08X at %d' % (r['reason'], r['pc'], total)); break
print('first dispatcher entry with lr==0x3C: %s (after ~%d ins)' % (hit['v'], total))
if hit['snap']:
    print('')
    print('它之前的 45 条（pc, lr, cpsr, sp, r0）：')
    for a, lr, cpsr, sp, r0 in hit['snap'][-45:]:
        print('   0x%08X lr=0x%08X cpsr=0x%08X(mode 0x%02X) sp=0x%08X r0=0x%08X'
              % (a, lr, cpsr, cpsr & 0x1F, sp, r0))
