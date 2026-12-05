# -*- coding: utf-8 -*-
# R4：直接给表 B 投一次事件（调用唤醒核心 0x0212A810，base=0x40A03808），看槽 3 会不会动。
import sys, os, gc, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R5, UC_ARM_REG_PC)
from k3ii.engine import snapshot as S
IMG = os.path.join(here, 'p0_image.bin')
SNAP = os.path.join(root, '_checkpoints', 'boot.k3s')
SENT = 0x40BFF000; SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
TB, ST = 0x409F8008, 0xF0
TBA = 0x40A01808; TBB = 0x40A03808
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return -1
def u8(mu, a):
    try: return bytes(mu.mem_read(a, 1))[0]
    except Exception: return -1
def invoke(mu, cpu, entry, r0v, r1v, r5v, limit):
    ok = {'s': False}
    def hook(u, a, sz, user):
        if a == SENT: ok['s'] = True; u.emu_stop()
    h = mu.hook_add(UC_HOOK_CODE, hook)
    c0 = mu.reg_read(UC_ARM_REG_CPSR); s0 = mu.reg_read(UC_ARM_REG_SP)
    l0 = mu.reg_read(UC_ARM_REG_LR); p0 = mu.reg_read(UC_ARM_REG_PC)
    r5old = mu.reg_read(UC_ARM_REG_R5)
    cpu._pending_irq = None; cpu._irq_due = False; cpu._due_irq = None; cpu._wfi_resume = None
    t0 = cpu.timer_enable; cpu.timer_enable = False
    mu.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
    mu.reg_write(UC_ARM_REG_LR, SENT); mu.reg_write(UC_ARM_REG_SP, SCRATCH + SCRATCH_SZ - 0x10)
    mu.reg_write(UC_ARM_REG_R0, r0v); mu.reg_write(UC_ARM_REG_R1, r1v)
    if r5v is not None: mu.reg_write(UC_ARM_REG_R5, r5v)
    try: cpu.run(entry=entry, max_ins=cpu.ins + limit)
    except UcError as e: ok['e'] = str(e)
    finally:
        mu.hook_del(h)
        mu.reg_write(UC_ARM_REG_CPSR, c0); mu.reg_write(UC_ARM_REG_SP, s0)
        mu.reg_write(UC_ARM_REG_LR, l0); mu.reg_write(UC_ARM_REG_PC, p0)
        mu.reg_write(UC_ARM_REG_R5, r5old)
        cpu.timer_enable = t0; cpu._stop_reason = ''
    return ok
def case(label, base, handle, mask, slot):
    img = open(IMG, 'rb').read()
    cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
    mu = cpu.mu; cpu.timer_enable = True
    try: mu.mem_read(SCRATCH, 4)
    except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
    mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
    cpu._stop_reason = ''; cpu.resume(cpu.ins + 200_000)
    t = TB + slot * ST
    before = (u8(mu, t + 0x3B), u32(mu, t + 0xE0))
    obj = base + (handle - 1) * (0x20 if base == TBA else 0x28)
    bm_before = u32(mu, obj + 0x1C)
    r = invoke(mu, cpu, 0x0212A810, base, handle, mask, 200_000)
    bm_after = u32(mu, obj + 0x1C)
    mid = (u8(mu, t + 0x3B), u32(mu, t + 0xE0))
    cpu.timer_enable = True; cpu._stop_reason = ''
    try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 3_000_000)
    except UcError: pass
    after = (u8(mu, t + 0x3B), u32(mu, t + 0xE0))
    print('%-22s 哨兵=%s 位图 %s->%s  槽%d 状态 %s->%s->%s  E0 %s->%s'
          % (label, r.get('s'), ('0x%08X' % bm_before), ('0x%08X' % bm_after),
             slot, before[0], mid[0], after[0], before[1], after[1]))
    del cpu; gc.collect()
case('对照（不投）', TBB, 1, 0, 3)
case('表B 句柄1 掩码1', TBB, 1, 1, 3)
case('表B 句柄1 掩码0xFFFF', TBB, 1, 0xFFFF, 3)
case('表A 句柄14 掩码7（对照）', TBA, 14, 0x07, 2)
