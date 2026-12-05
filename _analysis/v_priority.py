# -*- coding: utf-8 -*-
# V：边界判定 —— 槽 77 被唤醒 87 次却从未被调度。是“优先级饿死”还是“调度器坏了”？
#   做法：改它的优先级（探针，非模型），唤醒它，看是否被调度。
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
TB, ST = 0x409F8008, 0xF0
SLOT = 77
HANDLE = 128
MASK = 0x060B
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return -1
def u8(mu, a):
    try: return bytes(mu.mem_read(a, 1))[0]
    except Exception: return -1
def invoke2(mu, cpu, entry, r0v, r1v, limit):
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
    mu.reg_write(UC_ARM_REG_R0, r0v); mu.reg_write(UC_ARM_REG_R1, r1v)
    try: cpu.run(entry=entry, max_ins=cpu.ins + limit)
    except UcError as e: ok['e'] = str(e)
    finally:
        mu.hook_del(h)
        mu.reg_write(UC_ARM_REG_CPSR, c0); mu.reg_write(UC_ARM_REG_SP, s0)
        mu.reg_write(UC_ARM_REG_LR, l0); mu.reg_write(UC_ARM_REG_PC, p0)
        cpu.timer_enable = t0; cpu._stop_reason = ''
    return ok
def case(label, newprio):
    img = open(IMG, 'rb').read()
    cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
    mu = cpu.mu; cpu.timer_enable = True
    try: mu.mem_read(SCRATCH, 4)
    except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
    mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
    cpu._stop_reason = ''; cpu.resume(cpu.ins + 200_000)
    t = TB + SLOT * ST
    oldp = u8(mu, t + 0x3A)
    if newprio is not None:
        mu.mem_write(t + 0x3A, bytes([newprio & 0xFF]))
    before = (u8(mu, t + 0x3B), u32(mu, t + 0xE0))
    r = invoke2(mu, cpu, 0x0212A6E0, HANDLE, MASK, 200_000)
    mid = (u8(mu, t + 0x3B), u32(mu, t + 0xE0))
    cpu.timer_enable = True; cpu._stop_reason = ''
    try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 3_000_000)
    except UcError: pass
    after = (u8(mu, t + 0x3B), u32(mu, t + 0xE0))
    print('%-22s 优先级 %d->%s | 状态 %d->%d->%d | E0 %s->%s'
          % (label, oldp, newprio if newprio is not None else '不变',
             before[0], mid[0], after[0], ('0x%08X' % before[1]), ('0x%08X' % after[1])))
    del cpu; gc.collect()
case('原样（优先级不动）', None)
case('优先级改成 0', 0)
case('优先级改成 1', 1)
case('优先级改成 30', 30)
case('优先级改成 200', 200)
