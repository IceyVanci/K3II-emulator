# -*- coding: utf-8 -*-
# AG：谁调用 setter 0x02832B70（= 设几何 +0x18）并且传了 -8？
import sys, os, gc
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC)
from k3ii.engine import snapshot as S
IMG = os.path.join(here, 'p0_image.bin')
SNAP = os.path.join(root, '_checkpoints', 'boot.k3s')
SENT = 0x40BFF000; SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
OBJ67_10 = 0x40BBDBC8; SIB = 0x40B62868
SETTERS = [(0x02832B58, '+0x10'), (0x02832B60, '+0x0C'), (0x02832B68, '+0x14'),
           (0x02832B70, '+0x18'), (0x02832B88, '+0x00'), (0x02832B90, '+0x02'),
           (0x02832B98, '+0x08'), (0x02832BA0, '+0x09')]
img = open(IMG, 'rb').read()
cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu; cpu.timer_enable = True
try: mu.mem_read(SCRATCH, 4)
except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
cpu._stop_reason = ''; cpu.resume(cpu.ins + 200_000)
mu.mem_write(OBJ67_10, SIB.to_bytes(4, 'little'))
recs = []
def mk(off):
    def f(u, a, sz, user):
        if len(recs) < 40:
            recs.append((cpu.ins, a, off, u.reg_read(UC_ARM_REG_R0) & 0xFFFFFFFF,
                         u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF,
                         u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF))
    return f
for a, off in SETTERS:
    mu.hook_add(UC_HOOK_CODE, mk(off), begin=a, end=a)
def invoke2(a0, a1, limit):
    ok = {'s': False}
    def hook(u, a, sz, user):
        if a == SENT: ok['s'] = True; u.emu_stop()
    h = mu.hook_add(UC_HOOK_CODE, hook)
    c0 = mu.reg_read(UC_ARM_REG_CPSR); s0 = mu.reg_read(UC_ARM_REG_SP)
    l0 = mu.reg_read(UC_ARM_REG_LR); p0 = mu.reg_read(UC_ARM_REG_PC)
    cpu._pending_irq = None; cpu._irq_due = False; cpu._due_irq = None; cpu._wfi_resume = None
    t0 = cpu.timer_enable; cpu.timer_enable = False
    mu.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
    mu.reg_write(UC_ARM_REG_LR, SENT); mu.reg_write(UC_ARM_REG_SP, SCRATCH + SCRATCH_SZ - 0x10)
    mu.reg_write(UC_ARM_REG_R0, a0); mu.reg_write(UC_ARM_REG_R1, a1)
    try: cpu.run(entry=0x0212A6E0, max_ins=cpu.ins + limit)
    except UcError: pass
    finally:
        mu.hook_del(h)
        mu.reg_write(UC_ARM_REG_CPSR, c0); mu.reg_write(UC_ARM_REG_SP, s0)
        mu.reg_write(UC_ARM_REG_LR, l0); mu.reg_write(UC_ARM_REG_PC, p0)
        cpu.timer_enable = t0; cpu._stop_reason = ''
invoke2(107, 0x01, 200_000)
cpu.timer_enable = True; cpu._stop_reason = ''
try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 5_000_000)
except UcError: pass
print('setter 调用记录（ins, setter, 字段, r0=对象, r1=值, lr=返回地址）：')
for ins, a, off, r0, r1, lr in recs:
    print('   ins=%-11d 0x%08X %-5s r0=0x%08X r1=0x%08X lr=0x%08X' % (ins, a, off, r0, r1, lr))
