# -*- coding: utf-8 -*-
# AD：在访问器 0x024E259C 上挂钩子，记下“源对象”是谁。
import sys, os, gc, collections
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
GETTERS = [(0x024E2584, '+0x10'), (0x024E258C, '+0x0C'), (0x024E2594, '+0x14'),
           (0x024E259C, '+0x18'), (0x024E25A4, '+0x08b'), (0x024E25AC, '+0x09b')]
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return -1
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
        lr = u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF
        if not (0x02795700 <= lr <= 0x02795800): return
        if len(recs) < 12:
            recs.append((a, off, u.reg_read(UC_ARM_REG_R0) & 0xFFFFFFFF, lr))
    return f
for a, off in GETTERS:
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
print('从 0x02795764 里调用这些访问器时，源对象 r0 是：')
seen = set()
for a, off, r0, lr in recs:
    print('   访问器 0x%08X (%s)  r0 = 0x%08X  lr=0x%08X' % (a, off, r0, lr))
    seen.add(r0)
print('')
for r0 in sorted(seen):
    print('源对象 0x%08X 的字段：' % r0)
    for off in range(0, 0x20, 4):
        print('   +0x%02X = 0x%08X' % (off, u32(mu, r0 + off)))
