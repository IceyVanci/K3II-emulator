# -*- coding: utf-8 -*-
# S：手工对表 B 的等待者调用 0x0213F4FC(r0=就绪链头, r1=TCB)，看它是否被恢复并运行。
import sys, os, gc, collections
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
TB, ST = 0x409F8008, 0xF0
READY = 0x40308E20
RESUME = 0x0213F4FC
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
def case(label, slot, do_resume):
    img = open(IMG, 'rb').read()
    cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
    mu = cpu.mu; cpu.timer_enable = True
    try: mu.mem_read(SCRATCH, 4)
    except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
    mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
    cpu._stop_reason = ''; cpu.resume(cpu.ins + 200_000)
    t = TB + slot * ST
    prio = u8(mu, t + 0x3A)
    head = READY + prio * 8
    before = (u8(mu, t + 0x3B), u32(mu, t + 0xE0), u32(mu, t + 0x00), u32(mu, head))
    r = {'s': 'skip'}
    if do_resume:
        r = invoke2(mu, cpu, RESUME, head, t, 200_000)
    mid = (u8(mu, t + 0x3B), u32(mu, t + 0xE0), u32(mu, t + 0x00), u32(mu, head))
    dev = collections.Counter()
    devs = [(d.base, d.base + d.size) for d in cpu.router.devices]
    def on_w(u, a_, address, size, value, user):
        for lo, hi in devs:
            if lo <= address < hi:
                dev[address] += 1; break
    mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    cpu.timer_enable = True; cpu._stop_reason = ''
    try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 3_000_000)
    except UcError: pass
    after = (u8(mu, t + 0x3B), u32(mu, t + 0xE0))
    print('%-26s 哨兵=%s | 槽%d 状态 %d->%d->%d | E0 %s->%s | 就绪头 %s->%s | 设备写 %d'
          % (label, r.get('s'), slot, before[0], mid[0], after[0],
             ('0x%08X' % before[1]), ('0x%08X' % after[1]),
             ('0x%08X' % before[3]), ('0x%08X' % mid[3]), sum(dev.values())))
    del cpu; gc.collect()
case('对照（不恢复）', 3, False)
case('恢复 槽3 (表B 工人)', 3, True)
case('对照（不恢复）', 2, False)
case('恢复 槽2 (表A 事件等待者)', 2, True)
