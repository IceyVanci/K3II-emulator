# -*- coding: utf-8 -*-
# M4-A1: memory-level probe -- give the display mode object a real "height" and see if upload proceeds.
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
OBJ67_18 = 0x40BBDBC8; SIB = 0x40B62868
MODE = 0x40BBDC20
API = {0x024B73C0: 'api_upload', 0x024F41A8: 'drv_upload', 0x024F4D14: 'layer_upload'}
def invoke2(mu, cpu, a0, a1, limit):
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
def case(label, height, extra_fields):
    img = open(IMG, 'rb').read()
    cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
    mu = cpu.mu; cpu.timer_enable = True
    try: mu.mem_read(SCRATCH, 4)
    except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
    mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
    cpu._stop_reason = ''; cpu.resume(cpu.ins + 200_000)
    mu.mem_write(OBJ67_18, SIB.to_bytes(4, 'little'))
    if height is not None:
        mu.mem_write(MODE + 0x20, (height & 0xFFFF).to_bytes(2, 'little'))
    for off, val in (extra_fields or []):
        mu.mem_write(MODE + off, (val & 0xFFFF).to_bytes(2, 'little'))
    api = collections.Counter(); dpu = collections.Counter(); commits = {'n': 0}
    def on_api(u, a, sz, user): api[API[a]] += 1
    for a in API: mu.hook_add(UC_HOOK_CODE, on_api, begin=a, end=a)
    def on_w(u, a_, address, size, value, user):
        if 0x20800000 <= address < 0x20830000:
            dpu[address] += 1
            if address == 0x2080001C: commits['n'] += 1
    mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    invoke2(mu, cpu, 107, 0x01, 200_000)
    cpu.timer_enable = True; cpu._stop_reason = ''
    try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 10_000_000)
    except UcError: pass
    frames = 0
    for d in cpu.router.devices:
        if hasattr(d, 'frames'): frames = len(d.frames); break
    print('%-34s api=%s commits=%d dpu=%d frames=%d'
          % (label, dict(api), commits['n'], sum(dpu.values()), frames))
case('control (+ctx patch only)', None, None)
case('mode.height=1000', 1000, None)
case('mode.height=1000 + w/h', 1000, [(0x06, 1000), (0x08, 1000), (0x0A, 640), (0x0C, 480)])
