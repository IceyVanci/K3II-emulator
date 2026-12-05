# -*- coding: utf-8 -*-
# S2-b：把槽 66/67 唤醒后，有没有谁去填 0x40BBDBC8（对象 0x40BBDBB0 的 +0x18）？
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC)
from k3ii.engine import snapshot as S
IMG = os.path.join(here, 'p0_image.bin')
SNAP = os.path.join(root, '_checkpoints', 'boot.k3s')
SENT = 0x40BFF000; SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
FIELD = 0x40BBDBC8
TARGETS = [('66', 106, 0x01), ('67', 107, 0x01)]
def invoke(mu, cpu, entry, args, limit):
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
    mu.reg_write(UC_ARM_REG_R0, args[0]); mu.reg_write(UC_ARM_REG_R1, args[1])
    try: cpu.run(entry=entry, max_ins=cpu.ins + limit)
    except UcError as e: ok['e'] = str(e)
    finally:
        mu.hook_del(h)
        mu.reg_write(UC_ARM_REG_CPSR, c0); mu.reg_write(UC_ARM_REG_SP, s0)
        mu.reg_write(UC_ARM_REG_LR, l0); mu.reg_write(UC_ARM_REG_PC, p0)
        cpu.timer_enable = t0; cpu._stop_reason = ''
    return ok
img = open(IMG, 'rb').read()
cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu; cpu.timer_enable = True
try: mu.mem_read(SCRATCH, 4)
except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
cpu._stop_reason = ''; cpu.resume(cpu.ins + 200_000)
w = []
def on_w(u, a_, address, size, value, user):
    if len(w) < 20: w.append((cpu.ins, u.reg_read(UC_ARM_REG_PC), value & 0xFFFFFFFF))
mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=FIELD, end=FIELD + 3)
for name, h, m in TARGETS:
    r = invoke(mu, cpu, 0x0212A6E0, [h, m], 200_000)
    print('唤醒槽 %s = 到达哨兵 %s' % (name, r.get('s')))
cpu.timer_enable = True; cpu._stop_reason = ''
try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 5_000_000)
except UcError as e: print('UcError:', e)
print('')
print('0x%08X 被写 %d 次' % (FIELD, len(w)))
for ins, pc, v in w:
    print('   ins=%-11d pc=0x%08X value=0x%08X' % (ins, pc, v))
print('最终值 = 0x%08X' % int.from_bytes(bytes(mu.mem_read(FIELD, 4)), 'little'))
