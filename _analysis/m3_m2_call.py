# -*- coding: utf-8 -*-
# M3-M2: can the blob's keypad sampler be called directly on the A9 at its image address?
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import (UC_HOOK_CODE, UC_HOOK_MEM_UNMAPPED, UcError)
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC)
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
SENT = 0x40BFF000
SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
FUNC = 0x020DAF38
BUFS = (0x40BF0000, 0x40BF8000)
def invoke(mu, cpu, r0v, r1v, limit):
    ok = {'s': False}
    unm = []
    def hook(u, a, sz, user):
        if a == SENT: ok['s'] = True; u.emu_stop()
    def on_un(u, access, address, size, value, user):
        if len(unm) < 6: unm.append((access, address & 0xFFFFFFFF, size))
        return False
    h = mu.hook_add(UC_HOOK_CODE, hook)
    hu = mu.hook_add(UC_HOOK_MEM_UNMAPPED, on_un)
    c0 = mu.reg_read(UC_ARM_REG_CPSR); s0 = mu.reg_read(UC_ARM_REG_SP)
    l0 = mu.reg_read(UC_ARM_REG_LR); p0 = mu.reg_read(UC_ARM_REG_PC)
    cpu._pending_irq = None; cpu._irq_due = False; cpu._due_irq = None; cpu._wfi_resume = None
    t0 = cpu.timer_enable; cpu.timer_enable = False
    mu.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
    mu.reg_write(UC_ARM_REG_LR, SENT); mu.reg_write(UC_ARM_REG_SP, SCRATCH + SCRATCH_SZ - 0x10)
    mu.reg_write(UC_ARM_REG_R0, r0v); mu.reg_write(UC_ARM_REG_R1, r1v)
    err = ''
    try:
        cpu.run(entry=FUNC, max_ins=cpu.ins + limit)
    except UcError as e:
        err = str(e)[:60]
    finally:
        mu.hook_del(h); mu.hook_del(hu)
        mu.reg_write(UC_ARM_REG_CPSR, c0); mu.reg_write(UC_ARM_REG_SP, s0)
        mu.reg_write(UC_ARM_REG_LR, l0); mu.reg_write(UC_ARM_REG_PC, p0)
        cpu.timer_enable = t0; cpu._stop_reason = ''
    return ok['s'], unm, err, mu.reg_read(UC_ARM_REG_R0) & 0xFFFFFFFF
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_000_000)
mu = cpu.mu
try: mu.mem_read(SCRATCH, 4)
except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
for buf in BUFS:
    try: mu.mem_read(buf, 0x100)
    except Exception:
        mu.mem_map(buf & ~0xFFF, 0x1000)
    mu.mem_write(buf, bytes(0x100))
    for grp in (0, 1):
        s, unm, err, r0 = invoke(mu, cpu, buf, grp, 200_000)
        print('buf=0x%08X grp=%d -> sentinel=%s r0=%s unmapped=%s err=%s'
              % (buf, grp, s, hex(r0), unm, err or '-'))
