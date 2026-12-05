# -*- coding: utf-8 -*-
# M2-Z1: record svc#1 (save) vs svc#2 (return-to-user) pairing under the default entry.
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_CPSR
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
seq = []
ins_now = [0]
def mk(kind):
    def f(u, a, sz, user):
        if len(seq) < 400:
            seq.append((kind, ins_now[0], u.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF,
                        u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF,
                        u.reg_read(UC_ARM_REG_CPSR) & 0x1F))
    return f
uc.hook_add(UC_HOOK_CODE, mk('SVC1-save'), begin=0x020B4F78, end=0x020B4F78)
uc.hook_add(UC_HOOK_CODE, mk('SVC2-ret'), begin=0x020B516C, end=0x020B516C)
def counter(u, a, sz, user):
    pass
total = 0
r = None
for _ in range(30):
    r = core.run(max_ins=50_000, timeout_s=8.0)
    total += 50_000
    ins_now[0] = total
    if r['reason'] != 'count': break
print('ran %d stop-reason=%s pc=0x%08X svc=%s' % (total, r['reason'], r['pc'], dict(list(r['svc'].items())[:5])))
print('记录到的事件 %d 条：' % len(seq))
for kind, ins, sp, lr, mode in seq[:40]:
    print('   ins=%-8d %-10s sp=0x%08X lr=0x%08X mode=0x%02X' % (ins, kind, sp, lr, mode))
