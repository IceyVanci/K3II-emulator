# -*- coding: utf-8 -*-
# M5-E6：DPU ID 寄存器建模后，显示模块 init 0x024F3100 是否能走通
import sys, os, struct, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import *
from k3ii.engine import snapshot as S
import k3ii.devices.dpu as DPU
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
SENT = 0x40BFF000; SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
CFG = SCRATCH + 0x2000
INIT = 0x024F3100; SETMODE = 0x024F320C; CAP = 0x4041E8D0; STATE = 0x4041E878
API = 0x024B73C0; DRV = 0x024F41A8; LAYER = 0x024F4D14
OBJ67_18 = 0x40BBDBC8; SIB = 0x40B62868
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a,4)),'little')
    except Exception: return None
def call1(mu, cpu, fn, r0, r1, limit=300_000):
    ok = {'ret': False}
    def hook(u, a, sz, user):
        if a == SENT: ok['ret'] = True; u.emu_stop()
    h = mu.hook_add(UC_HOOK_CODE, hook)
    c0 = mu.reg_read(UC_ARM_REG_CPSR); s0 = mu.reg_read(UC_ARM_REG_SP)
    l0 = mu.reg_read(UC_ARM_REG_LR); p0 = mu.reg_read(UC_ARM_REG_PC)
    cpu._pending_irq=None; cpu._irq_due=False; cpu._due_irq=None; cpu._wfi_resume=None
    t0 = cpu.timer_enable; cpu.timer_enable = False
    mu.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
    mu.reg_write(UC_ARM_REG_LR, SENT); mu.reg_write(UC_ARM_REG_SP, SCRATCH+0x3000)
    mu.reg_write(UC_ARM_REG_R0, r0); mu.reg_write(UC_ARM_REG_R1, r1)
    mu.reg_write(UC_ARM_REG_R2, 0); mu.reg_write(UC_ARM_REG_R3, 0)
    ret = None; lastpc = None
    try:
        cpu.run(entry=fn, max_ins=cpu.ins + limit)
        lastpc = mu.reg_read(UC_ARM_REG_PC)
        if ok['ret']: ret = mu.reg_read(UC_ARM_REG_R0)
    except UcError as e:
        print('    UcError', e)
    finally:
        mu.hook_del(h)
        mu.reg_write(UC_ARM_REG_CPSR, c0); mu.reg_write(UC_ARM_REG_SP, s0)
        mu.reg_write(UC_ARM_REG_LR, l0); mu.reg_write(UC_ARM_REG_PC, p0)
        cpu.timer_enable = t0; cpu._stop_reason = ''
    return ok['ret'], ret, lastpc
def build_cfg(mu, w, h):
    words = [0, 0, 0, w, h, 0, 0, w, h]
    mu.mem_write(CFG, b''.join(struct.pack('<I', x) for x in words))
def run(label, use_ident):
    old = dict(DPU.IDENT_REGISTERS)
    DPU.IDENT_REGISTERS.clear()
    if use_ident: DPU.IDENT_REGISTERS.update(old)
    try:
        img = open(IMG,'rb').read()
        cpu,_ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
        mu = cpu.mu; cpu.timer_enable = True
        try: mu.mem_read(SCRATCH,4)
        except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
        mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4,'little'))
        cpu._stop_reason=''; cpu.resume(cpu.ins + 200_000)
        print('== %s ==' % label)
        print('   init 前 state = %08X %08X' % (u32(mu, STATE), u32(mu, STATE+4)))
        ok, ret, pc = call1(mu, cpu, INIT, 0, 0)
        print('   init 返回=%s r0=%s lastpc=%s' % (ok, ('%08X'%ret if ret is not None else 'None'), ('%08X'%pc if pc else '-')))
        print('   init 后 state = %08X %08X' % (u32(mu, STATE), u32(mu, STATE+4)))
        build_cfg(mu, 1280, 720)
        ok2, ret2, pc2 = call1(mu, cpu, SETMODE, 0, CFG)
        print('   setmode 返回=%s r0=%s lastpc=%s' % (ok2, ('%08X'%ret2 if ret2 is not None else 'None'), ('%08X'%pc2 if pc2 else '-')))
        print('   能力 = %08X %08X' % (u32(mu, CAP), u32(mu, CAP+4)))
        mu.mem_write(OBJ67_18, SIB.to_bytes(4,'little'))
        calls = collections.Counter(); commits = {'n':0}; dpu = collections.Counter()
        def hc(u, a, sz, user):
            if a == API: calls['api'] += 1
            elif a == DRV: calls['drv'] += 1
            elif a == LAYER: calls['layer'] += 1
        def hw(u, a, address, size, value, user):
            if 0x20800000 <= address < 0x20830000:
                dpu[address] += 1
                if address == 0x2080001C: commits['n'] += 1
        hs2 = [];
        for a in (API, DRV, LAYER): hs2.append(mu.hook_add(UC_HOOK_CODE, hc, None, a, a))
        hs2.append(mu.hook_add(UC_HOOK_MEM_WRITE, hw, None, 0x20800000, 0x2082FFFF))
        call1(mu, cpu, 0x0212A6E0, 107, 0x01)
        cpu.timer_enable = True; cpu._stop_reason = ''
        try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 400_000)
        except UcError as e: print('   UcError', e)
        frames = 0
        for d in cpu.router.devices:
            if hasattr(d,'frames'): frames = len(d.frames); break
        print('   上传：api=%d drv=%d layer=%d commits=%d dpu写=%d frames=%d' %
              (calls['api'], calls['drv'], calls['layer'], commits['n'], sum(dpu.values()), frames))
    finally:
        DPU.IDENT_REGISTERS.clear(); DPU.IDENT_REGISTERS.update(old)
run('对照：ID 寄存器不建模', False)
run('建模：0x20800514 读作 0x20', True)
