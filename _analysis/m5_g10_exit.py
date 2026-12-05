# -*- coding: utf-8 -*-
# M5-G10：能力+描述符都补齐后，drv_upload 的退出点
import sys, os, struct, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import *
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
STUB = SCRATCH + 0x7FF0; CFG = SCRATCH + 0x2000; SENT = SCRATCH + 0x4000
INIT = 0x024F3100; SETMODE = 0x024F320C; PUMP = 0x024F4ABC; DRV = 0x024F41A8
LO = DRV; HI = 0x024F4500; CAP = 0x4041E8D0
OBJ67_18 = 0x40BBDBC8; SIB = 0x40B62868
REGS = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4,
        UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9,
        UC_ARM_REG_R10, UC_ARM_REG_R11, UC_ARM_REG_R12, UC_ARM_REG_SP, UC_ARM_REG_LR,
        UC_ARM_REG_PC, UC_ARM_REG_CPSR]
BUSY = {'v': False}
def u32(uc, a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),'little')
    except Exception: return None
def call_ctx(uc, cpu, fn, r0, r1, limit=150_000):
    BUSY['v'] = True
    saved = [uc.reg_read(r) for r in REGS]
    uc.reg_write(UC_ARM_REG_LR, STUB)
    uc.reg_write(UC_ARM_REG_R0, r0); uc.reg_write(UC_ARM_REG_R1, r1)
    uc.reg_write(UC_ARM_REG_R2, 0); uc.reg_write(UC_ARM_REG_R3, 0)
    try: cpu.run(entry=fn, max_ins=cpu.ins + limit)
    except UcError: pass
    finally:
        for r, v in zip(REGS, saved): uc.reg_write(r, v)
        BUSY['v'] = False
def deliver(uc, cpu):
    saved = [uc.reg_read(r) for r in REGS]
    c0 = uc.reg_read(UC_ARM_REG_CPSR)
    cpu._pending_irq=None; cpu._irq_due=False; cpu._due_irq=None; cpu._wfi_resume=None
    t0 = cpu.timer_enable; cpu.timer_enable = False
    uc.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
    uc.reg_write(UC_ARM_REG_LR, SENT); uc.reg_write(UC_ARM_REG_SP, SCRATCH + 0x3000)
    uc.reg_write(UC_ARM_REG_R0, 107); uc.reg_write(UC_ARM_REG_R1, 0x01)
    try: cpu.run(entry=0x0212A6E0, max_ins=cpu.ins + 200_000)
    except UcError: pass
    for r, v in zip(REGS, saved): uc.reg_write(r, v)
    cpu.timer_enable = t0; cpu._stop_reason = ''
cpu,_ = S.restore(open(IMG,'rb').read(), S.read(SNAP), mode='strict', with_devices=True)
uc = cpu.mu; cpu.timer_enable = True
try: uc.mem_read(SCRATCH,4)
except Exception: uc.mem_map(SCRATCH, SCRATCH_SZ)
uc.mem_write(STUB, (0xEAFFFFFE).to_bytes(4,'little'))
uc.mem_write(SENT, (0xEAFFFFFE).to_bytes(4,'little'))
cpu.resume(cpu.ins + 200_000)
uc.mem_write(CFG, b''.join(struct.pack('<I', x) for x in [0,0,0,1280,720,0,0,1280,720]))
uc.mem_write(OBJ67_18, SIB.to_bytes(4,'little'))
state = {'cap': False}; trace = []
def on_pump(u, addr, size, user):
    if BUSY['v'] or state['cap']: return
    state['cap'] = True
    call_ctx(u, cpu, INIT, 0, 0)
    call_ctx(u, cpu, SETMODE, 0, CFG)
def on_drv(u, a, size, user):
    if BUSY['v']: return
    r0 = u.reg_read(UC_ARM_REG_R0); r1 = u.reg_read(UC_ARM_REG_R1)
    try:
        triple = int.from_bytes(bytes(u.mem_read(r1,4)),'little')
        u.mem_write(triple + 8, (240).to_bytes(4,'little'))
        u.mem_write(triple + 0xC, (240).to_bytes(4,'little'))
        u.mem_write(r0 + 0x10, (0).to_bytes(4,'little'))
    except Exception: pass
def on_code(u, a, size, user):
    if BUSY['v']: return
    if len(trace) < 4000: trace.append(a)
uc.hook_add(UC_HOOK_CODE, on_pump, None, PUMP, PUMP)
uc.hook_add(UC_HOOK_CODE, on_drv, None, DRV, DRV)
uc.hook_add(UC_HOOK_CODE, on_code, None, LO, HI)
deliver(uc, cpu)
cpu.timer_enable = True; cpu._stop_reason = ''
try: cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 300_000)
except UcError: pass
trace.clear()
deliver(uc, cpu)
cpu.timer_enable = True; cpu._stop_reason = ''
try: cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 400_000)
except UcError: pass
print('能力=%s/%s  追踪点=%d' % (u32(uc, CAP), u32(uc, CAP+4), len(trace)))
if trace:
    uniq = []
    for a in trace:
        if a not in uniq: uniq.append(a)
    print('唯一 PC: ' + ' '.join('%08X' % a for a in uniq))
    print('最后 10 条: ' + ' '.join('%08X' % a for a in trace[-10:]))
