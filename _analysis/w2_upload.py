# -*- coding: utf-8 -*-
# W2：单独喂槽 67（上传路径），以及“先喂 65 再喂 67”，看能否走到层上传/提交。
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
DPU_LO, DPU_HI = 0x20800000, 0x20830000
OBJ67_10 = 0x40BBDBC8; SIB = 0x40B62868
API = {0x024B72C4: 'api_present', 0x024B73C0: 'api_upload', 0x024F4050: 'drv_present',
       0x024F41A8: 'drv_upload', 0x024F4D14: 'layer_upload', 0x024F366C: 'dpu_main',
       0x024F34A4: 'dpu34A4'}
def invoke2(mu, cpu, entry, a0, a1, limit):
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
    try: cpu.run(entry=entry, max_ins=cpu.ins + limit)
    except UcError: pass
    finally:
        mu.hook_del(h)
        mu.reg_write(UC_ARM_REG_CPSR, c0); mu.reg_write(UC_ARM_REG_SP, s0)
        mu.reg_write(UC_ARM_REG_LR, l0); mu.reg_write(UC_ARM_REG_PC, p0)
        cpu.timer_enable = t0; cpu._stop_reason = ''
    return ok
def run_case(label, plan, patch=True):
    img = open(IMG, 'rb').read()
    cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
    mu = cpu.mu; cpu.timer_enable = True
    try: mu.mem_read(SCRATCH, 4)
    except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
    mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
    cpu._stop_reason = ''; cpu.resume(cpu.ins + 200_000)
    if patch: mu.mem_write(OBJ67_10, SIB.to_bytes(4, 'little'))
    api = collections.Counter(); dpu = collections.Counter(); commits = {'n': 0}
    def on_api(u, a, sz, user): api[API[a]] += 1
    for a in API: mu.hook_add(UC_HOOK_CODE, on_api, begin=a, end=a)
    def on_w(u, a_, address, size, value, user):
        if DPU_LO <= address < DPU_HI:
            dpu[address] += 1
            if address == 0x2080001C: commits['n'] += 1
    mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    for step in plan:
        kind = step[0]
        if kind == 'wake':
            invoke2(mu, cpu, 0x0212A6E0, step[1], step[2], 200_000)
        elif kind == 'run':
            cpu.timer_enable = True; cpu._stop_reason = ''
            try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + step[1])
            except UcError: pass
    frames = cap = None
    for d in cpu.router.devices:
        if hasattr(d, 'frames') and hasattr(d, 'capture'):
            frames, cap = len(d.frames), len(d.capture); break
    print('%-34s api=%s' % (label, dict(api)))
    print('%-34s 提交(0x2080001C)=%d  DPU写=%d 前5:%s  frames=%s'
          % ('', commits['n'], sum(dpu.values()),
             [(('0x%08X' % a), n) for a, n in dpu.most_common(5)], frames))
    del cpu; gc.collect()
run_case('对照（只 patch 不投）', [('run', 3_000_000)])
run_case('只投 107/0x01 然后跑 10M', [('wake', 107, 0x01), ('run', 10_000_000)])
run_case('先投105跑1M，再投107跑10M', [('wake', 105, 0x04), ('run', 1_000_000),
                                       ('wake', 107, 0x01), ('run', 10_000_000)])
