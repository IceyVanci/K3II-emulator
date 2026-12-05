# -*- coding: utf-8 -*-
# P0'-a：槽 77 的等待掩码是 0x060B，它实际只收到 0x02（周期 tick 位）。
#   把**其余位**（0x0609）投给它，看它会不会做“实事”。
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
TCB77 = 0x409FC838
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return -1
def u8(mu, a):
    try: return bytes(mu.mem_read(a, 1))[0]
    except Exception: return -1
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
def run_case(label, mask):
    img = open(IMG, 'rb').read()
    cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
    mu = cpu.mu; cpu.timer_enable = True
    try: mu.mem_read(SCRATCH, 4)
    except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
    mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
    cpu._stop_reason = ''; cpu.resume(cpu.ins + 200_000)
    before = (u8(mu, TCB77 + 0x3B), u32(mu, TCB77 + 0xE0), u32(mu, TCB77 + 0x54))
    dev = collections.Counter()
    devs = [(d.base, d.base + d.size, d.name if hasattr(d, 'name') else '?') for d in cpu.router.devices]
    def on_w(u, a_, address, size, value, user):
        for lo, hi, nm in devs:
            if lo <= address < hi:
                dev[(nm, address)] += 1
                break
    mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    inj = ''
    if mask is not None:
        r = invoke(mu, cpu, 0x0212A6E0, [128, mask], 200_000)
        inj = 'reached_sentinel=%s' % r.get('s')
    after_inj = (u8(mu, TCB77 + 0x3B), u32(mu, TCB77 + 0xE0))
    cpu.timer_enable = True; cpu._stop_reason = ''
    try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 3_000_000)
    except UcError: pass
    after = (u8(mu, TCB77 + 0x3B), u32(mu, TCB77 + 0xE0))
    top = dev.most_common(6)
    print('%-10s 注入=%s 槽77 状态:%s->%s(E0:%s->%s) 设备写 %d 次 %s'
          % (label, inj or '无', before[0], after[0], before[1], after[1],
             sum(dev.values()), [(('0x%08X' % a), n) for (nm, a), n in top]))
    del cpu; gc.collect()
run_case('对照', None)
run_case('投 0x0609', 0x0609)
run_case('投 0x0001', 0x0001)
run_case('投 0x0608', 0x0608)
