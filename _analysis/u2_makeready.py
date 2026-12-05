# -*- coding: utf-8 -*-
# U2：唤醒核心对等待者做的正是 `0x0213F008(tcb)`（make_ready）。
#     手工对表 B 的工人槽 3 调它，看任务是否真的被恢复并运行。
import sys, os, gc, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_PC)
from k3ii.engine import snapshot as S
IMG = os.path.join(here, 'p0_image.bin')
SNAP = os.path.join(root, '_checkpoints', 'boot.k3s')
SENT = 0x40BFF000; SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
TB, ST = 0x409F8008, 0xF0
WORKER_ROUTINE = 0x026FEA50
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return -1
def u8(mu, a):
    try: return bytes(mu.mem_read(a, 1))[0]
    except Exception: return -1
def invoke1(mu, cpu, entry, r0v, limit):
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
    mu.reg_write(UC_ARM_REG_R0, r0v)
    try: cpu.run(entry=entry, max_ins=cpu.ins + limit)
    except UcError as e: ok['e'] = str(e)
    finally:
        mu.hook_del(h)
        mu.reg_write(UC_ARM_REG_CPSR, c0); mu.reg_write(UC_ARM_REG_SP, s0)
        mu.reg_write(UC_ARM_REG_LR, l0); mu.reg_write(UC_ARM_REG_PC, p0)
        cpu.timer_enable = t0; cpu._stop_reason = ''
    return ok
def case(label, slot, do_ready):
    img = open(IMG, 'rb').read()
    cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
    mu = cpu.mu; cpu.timer_enable = True
    try: mu.mem_read(SCRATCH, 4)
    except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
    mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
    cpu._stop_reason = ''; cpu.resume(cpu.ins + 200_000)
    t = TB + slot * ST
    worker_hits = {'n': 0}
    def wh(u, a, sz, user): worker_hits['n'] += 1
    mu.hook_add(UC_HOOK_CODE, wh, begin=WORKER_ROUTINE, end=WORKER_ROUTINE)
    before = (u8(mu, t + 0x3B), u32(mu, t + 0xE0), u32(mu, t + 0x50))
    r = {'s': 'skip'}
    if do_ready: r = invoke1(mu, cpu, 0x0213F008, t, 100_000)
    mid = (u8(mu, t + 0x3B), u32(mu, t + 0xE0))
    cpu.timer_enable = True; cpu._stop_reason = ''
    try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 3_000_000)
    except UcError: pass
    after = (u8(mu, t + 0x3B), u32(mu, t + 0xE0))
    print('%-28s 哨兵=%s | 槽%2d 状态 %d->%d->%d | E0 %s->%s | 工人体取指 %d'
          % (label, r.get('s'), slot, before[0], mid[0], after[0],
             ('0x%08X' % before[1]), ('0x%08X' % after[1]), worker_hits['n']))
    del cpu; gc.collect()
case('对照（不调 make_ready）槽3', 3, False)
case('make_ready(槽3 TCB)', 3, True)
case('对照（不调）槽2', 2, False)
case('make_ready(槽2 TCB)', 2, True)
