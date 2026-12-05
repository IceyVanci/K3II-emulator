# -*- coding: utf-8 -*-
# M5-G2：任务上下文里补 init+setmode（能力=1280x720），再看上传门禁走到哪
import sys, os, struct, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import *
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
STUB = SCRATCH + 0x7FF0; CFG = SCRATCH + 0x2000; SENT = SCRATCH + 0x4000
INIT = 0x024F3100; SETMODE = 0x024F320C; PUMP = 0x024F4ABC; LAYER = 0x024F4D14
DRV = 0x024F41A8; API = 0x024B73C0
STATE = 0x4041E878; CAP = 0x4041E8D0
OBJ67_18 = 0x40BBDBC8; SIB = 0x40B62868
REGS = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4,
        UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9,
        UC_ARM_REG_R10, UC_ARM_REG_R11, UC_ARM_REG_R12, UC_ARM_REG_SP, UC_ARM_REG_LR,
        UC_ARM_REG_PC, UC_ARM_REG_CPSR]
BUSY = {'v': False}
def u32(uc, a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),'little')
    except Exception: return None
def fmt(v):
    return 'None' if v is None else '%08X' % v
def call_in_context(uc, cpu, fn, r0, r1, limit=150_000):
    BUSY['v'] = True
    saved = [uc.reg_read(r) for r in REGS]
    uc.reg_write(UC_ARM_REG_LR, STUB)
    uc.reg_write(UC_ARM_REG_R0, r0); uc.reg_write(UC_ARM_REG_R1, r1)
    uc.reg_write(UC_ARM_REG_R2, 0); uc.reg_write(UC_ARM_REG_R3, 0)
    ret = None
    try:
        cpu.run(entry=fn, max_ins=cpu.ins + limit)
        ret = uc.reg_read(UC_ARM_REG_R0)
    except UcError:
        ret = None
    finally:
        for r, v in zip(REGS, saved):
            uc.reg_write(r, v)
        BUSY['v'] = False
    return ret
def deliver(uc, cpu, handle, bit):
    saved = [uc.reg_read(r) for r in REGS]
    c0 = uc.reg_read(UC_ARM_REG_CPSR); s0 = uc.reg_read(UC_ARM_REG_SP)
    cpu._pending_irq=None; cpu._irq_due=False; cpu._due_irq=None; cpu._wfi_resume=None
    t0 = cpu.timer_enable; cpu.timer_enable = False
    uc.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
    uc.reg_write(UC_ARM_REG_LR, SENT); uc.reg_write(UC_ARM_REG_SP, SCRATCH + 0x3000)
    uc.reg_write(UC_ARM_REG_R0, handle); uc.reg_write(UC_ARM_REG_R1, bit)
    try:
        cpu.run(entry=0x0212A6E0, max_ins=cpu.ins + 200_000)
    except UcError:
        pass
    for r, v in zip(REGS, saved):
        uc.reg_write(r, v)
    cpu.timer_enable = t0; cpu._stop_reason = ''
def case(label, patch_desc):
    cpu,_ = S.restore(open(IMG,'rb').read(), S.read(SNAP), mode='strict', with_devices=True)
    uc = cpu.mu; cpu.timer_enable = True
    try: uc.mem_read(SCRATCH,4)
    except Exception: uc.mem_map(SCRATCH, SCRATCH_SZ)
    uc.mem_write(STUB, (0xEAFFFFFE).to_bytes(4,'little'))
    uc.mem_write(SENT, (0xEAFFFFFE).to_bytes(4,'little'))
    cpu.resume(cpu.ins + 200_000)
    words = [0, 0, 0, 1280, 720, 0, 0, 1280, 720]
    uc.mem_write(CFG, b''.join(struct.pack('<I', x) for x in words))
    uc.mem_write(OBJ67_18, SIB.to_bytes(4,'little'))
    calls = collections.Counter(); commits = {'n':0}; dpuw = collections.Counter()
    notes = []
    armed = {'n': 0}
    desc_seen = []
    def on_pump(u, addr, size, user):
        if BUSY['v'] or armed['n'] >= 1:
            return
        armed['n'] += 1
        ri = call_in_context(u, cpu, INIT, 0, 0)
        rs = call_in_context(u, cpu, SETMODE, 0, CFG)
        notes.append('任务上下文注入：init=%s setmode=%s 能力=%s/%s' %
                     (fmt(ri), fmt(rs), fmt(u32(u, CAP)), fmt(u32(u, CAP+4))))
        if patch_desc:
            notes.append('  本轮还会在 drv_upload 入口改描述符（宽/高=240，+0x10=0）')
    def on_f(u, a, size, user):
        calls[a] += 1
    def on_drv(u, a, size, user):
        if patch_desc and not desc_seen:
            r0 = u.reg_read(UC_ARM_REG_R0); r1 = u.reg_read(UC_ARM_REG_R1)
            try:
                triple = int.from_bytes(bytes(u.mem_read(r1,4)),'little')
                u.mem_write(triple + 8, (240).to_bytes(4,'little'))
                u.mem_write(triple + 0xC, (240).to_bytes(4,'little'))
                old = int.from_bytes(bytes(u.mem_read(r0+0x10,4)),'little')
                u.mem_write(r0 + 0x10, (0).to_bytes(4,'little'))
                desc_seen.append((r0, triple, old))
                notes.append('  描述符 %08X(+0x10 原 %08X) triple %08X 宽/高 -> 240' % (r0, old, triple))
            except Exception as e:
                notes.append('  改描述符失败 %s' % e)
    def hw(u, a, address, size, value, user):
        if 0x20800000 <= address < 0x20830000:
            dpuw[address] += 1
            if address == 0x2080001C:
                commits['n'] += 1
    uc.hook_add(UC_HOOK_CODE, on_pump, None, PUMP, PUMP)
    for t in (API, DRV, LAYER, INIT, SETMODE):
        uc.hook_add(UC_HOOK_CODE, on_f, None, t, t)
    uc.hook_add(UC_HOOK_CODE, on_drv, None, DRV, DRV)
    uc.hook_add(UC_HOOK_MEM_WRITE, hw, None, 0x20800000, 0x2082FFFF)
    deliver(uc, cpu, 107, 0x01)
    cpu.timer_enable = True; cpu._stop_reason = ''
    try: cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 400_000)
    except UcError: pass
    deliver(uc, cpu, 107, 0x01)
    cpu.timer_enable = True; cpu._stop_reason = ''
    try: cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 400_000)
    except UcError: pass
    frames = 0
    for d in cpu.router.devices:
        if hasattr(d,'frames'): frames = len(d.frames); break
    print('== %s ==' % label)
    for ln in notes: print('  ' + ln)
    print('  api=%d drv=%d layer=%d commits=%d dpu=%d frames=%d 能力=%s/%s' %
          (calls[API], calls[DRV], calls[LAYER], commits['n'], sum(dpuw.values()), frames,
           fmt(u32(uc, CAP)), fmt(u32(uc, CAP+4))))
case('A 只补能力（setmode 成功）', False)
case('B 补能力 + 改描述符', True)
