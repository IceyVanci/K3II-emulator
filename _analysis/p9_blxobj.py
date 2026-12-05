# -*- coding: utf-8 -*-
# P9：槽 67 在 0x02753070 的 blx 之前，把对象/vtable/entry2 全部打出来。
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                               UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_PC)
from k3ii.engine import snapshot as S
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
IMG = os.path.join(here, 'p0_image.bin')
SNAP = os.path.join(root, '_checkpoints', 'boot.k3s')
SENT = 0x40BFF000; SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a & 0xFFFFFFFF, 4)), 'little')
    except Exception: return None
img = open(IMG, 'rb').read()
cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu; cpu.timer_enable = True
try: mu.mem_read(SCRATCH, 4)
except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
cpu._stop_reason = ''; cpu.resume(cpu.ins + 200_000)
# 唤醒槽 67
def hook0(u, a, size, user):
    if a == SENT: u.emu_stop()
h = mu.hook_add(UC_HOOK_CODE, hook0)
c0 = mu.reg_read(UC_ARM_REG_CPSR); s0 = mu.reg_read(UC_ARM_REG_SP)
l0 = mu.reg_read(UC_ARM_REG_LR); p0 = mu.reg_read(UC_ARM_REG_PC)
cpu._pending_irq = None; cpu._irq_due = False; cpu._due_irq = None; cpu._wfi_resume = None
t0 = cpu.timer_enable; cpu.timer_enable = False
mu.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
mu.reg_write(UC_ARM_REG_LR, SENT); mu.reg_write(UC_ARM_REG_SP, SCRATCH + SCRATCH_SZ - 0x10)
mu.reg_write(UC_ARM_REG_R0, 107); mu.reg_write(UC_ARM_REG_R1, 0x01)
try: cpu.run(entry=0x0212A6E0, max_ins=cpu.ins + 200_000)
finally:
    mu.hook_del(h)
    mu.reg_write(UC_ARM_REG_CPSR, c0); mu.reg_write(UC_ARM_REG_SP, s0)
    mu.reg_write(UC_ARM_REG_LR, l0); mu.reg_write(UC_ARM_REG_PC, p0)
    cpu.timer_enable = t0; cpu._stop_reason = ''
recs = []
def on_blx(u, a, size, user):
    r4 = u.reg_read(UC_ARM_REG_R4)
    obj = u32(u, r4 + 0x18)
    vt = u32(u, obj) if obj is not None else None
    e2 = u32(u, vt + 8) if vt else None
    r3 = u.reg_read(UC_ARM_REG_R3)
    if len(recs) < 10:
        recs.append((a, r4, obj, vt, e2, r3 & 0xFFFFFFFF))
mu.hook_add(UC_HOOK_CODE, on_blx, begin=0x02753070, end=0x02753070)
cpu.timer_enable = True; cpu._stop_reason = ''
for step in range(120):
    cpu._stop_reason = ''
    try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 50_000)
    except UcError as e:
        print('UcError:', e); break
    if mu.reg_read(UC_ARM_REG_PC) == 0: break
print('命中 0x02753070 的次数:', len(recs))
print('pc         r4          obj=[r4+0x18]  vtable      vtable[2]   r3(实际目标)')
for a, r4, obj, vt, e2, r3 in recs:
    print('0x%08X  0x%08X  0x%08X   0x%08X  0x%08X  0x%08X'
          % (a, r4, obj if obj is not None else 0, vt if vt is not None else 0,
             e2 if e2 is not None else 0, r3))
print('')
print('最终 PC = 0x%08X  stop=%s' % (mu.reg_read(UC_ARM_REG_PC), cpu._stop_reason))
