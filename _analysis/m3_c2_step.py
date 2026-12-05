# -*- coding: utf-8 -*-
# M3-C2: at the preserved auto-stop state, single-step 0x3C and see what happens.
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_INTR, UcError
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_CPSR, UC_ARM_REG_SP
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True)
cpu.timer_enable = True; cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
for _ in range(200):
    r = core.run(max_ins=10_000, timeout_s=8.0)
    if getattr(core, 'unknown_intr', None) is not None: break
    if r['reason'] != 'count': break
uc = core.uc
print('stop pc=0x%08X cpsr=0x%08X sp=0x%08X' % (uc.reg_read(UC_ARM_REG_PC), uc.reg_read(UC_ARM_REG_CPSR), uc.reg_read(UC_ARM_REG_SP)))
trace = []
def on_c(u, a, sz, user):
    trace.append((a, u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF))
    if len(trace) > 8: u.emu_stop()
def on_i(u, intno, user):
    trace.append(('INTR', intno))
    u.emu_stop()
uc.hook_add(UC_HOOK_CODE, on_c)
uc.hook_add(UC_HOOK_INTR, on_i)
err = None
try:
    uc.emu_start(0x3C, 0, count=6)
except UcError as e:
    err = str(e)
print('emu_start(0x3C) err=%s' % err)
print('trace: %s' % [(('0x%08X' % t[0]) if isinstance(t[0], int) else t[0], ('0x%08X' % t[1]) if isinstance(t[1], int) else '') for t in trace])
