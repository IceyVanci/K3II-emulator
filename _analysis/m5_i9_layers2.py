# -*- coding: utf-8 -*-
# M5-I9：补齐层描述符的 +0x10/+0x12/+0x16，再试设层
import sys, os, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import *
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
STUB = SCRATCH + 0x7FF0; SENT = SCRATCH + 0x4000; CFGB = SCRATCH + 0x5000
PUMP = 0x024F4ABC; INIT = 0x024B6FE8; SETLAYERS = 0x024F3C20
STATE = 0x4041E878; LAYTAB = 0x404A7900
LO, HI = 0x024F3C20, 0x024F3E20
OBJ67_18 = 0x40BBDBC8; SIB = 0x40B62868
REGS = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4,
        UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9,
        UC_ARM_REG_R10, UC_ARM_REG_R11, UC_ARM_REG_R12, UC_ARM_REG_SP, UC_ARM_REG_LR,
        UC_ARM_REG_PC, UC_ARM_REG_CPSR]
BUSY = {'v': False}; AT_STUB = {'v': False}; TRACE = []
def u32(uc, a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),'little')
    except Exception: return None
def call_ctx(uc, cpu, fn, r0=0, r1=0, limit=80_000):
    BUSY['v'] = True; AT_STUB['v'] = False
    saved = [uc.reg_read(r) for r in REGS]
    uc.reg_write(UC_ARM_REG_LR, STUB)
    uc.reg_write(UC_ARM_REG_R0, r0); uc.reg_write(UC_ARM_REG_R1, r1)
    uc.reg_write(UC_ARM_REG_R2, 0); uc.reg_write(UC_ARM_REG_R3, 0)
    try: cpu.run(entry=fn, max_ins=cpu.ins + limit)
    except UcError: pass
    finally:
        ret = uc.reg_read(UC_ARM_REG_R0) if AT_STUB['v'] else None
        for r, v in zip(REGS, saved): uc.reg_write(r, v)
        cpu._stop_reason = ''; BUSY['v'] = False
    return ret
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
def build_cfg(w, h, pitch, nlay, lw, lh, extra):
    buf = bytearray(0x40)
    buf[0] = 2; buf[1] = 2; buf[0x1C] = 0x10; buf[0x1D] = nlay
    struct.pack_into('<I', buf, 4, 0); struct.pack_into('<I', buf, 8, 0)
    struct.pack_into('<I', buf, 0xC, w); struct.pack_into('<I', buf, 0x10, h)
    struct.pack_into('<I', buf, 0x14, pitch); struct.pack_into('<I', buf, 0x18, h)
    o = 0x20
    struct.pack_into('<I', buf, o, 0); struct.pack_into('<I', buf, o+4, 0)
    struct.pack_into('<I', buf, o+8, lw); struct.pack_into('<I', buf, o+0xC, lh)
    if extra:
        struct.pack_into('<H', buf, o+0x10, 1)
        struct.pack_into('<H', buf, o+0x12, 0x7FFF)
        buf[o+0x16] = 4
    return bytes(buf)
cpu,_ = S.restore(open(IMG,'rb').read(), S.read(SNAP), mode='strict', with_devices=True)
uc = cpu.mu; cpu.timer_enable = True
try: uc.mem_read(SCRATCH,4)
except Exception: uc.mem_map(SCRATCH, SCRATCH_SZ)
uc.mem_write(STUB, (0xEAFFFFFE).to_bytes(4,'little'))
uc.mem_write(SENT, (0xEAFFFFFE).to_bytes(4,'little'))
cpu.resume(cpu.ins + 200_000)
uc.mem_write(OBJ67_18, SIB.to_bytes(4,'little'))
def on_stub(u, a, size, user):
    if a == STUB:
        AT_STUB['v'] = True; u.emu_stop()
uc.hook_add(UC_HOOK_CODE, on_stub, None, STUB, STUB)
def on_code(u, a, size, user):
    if BUSY['v'] and len(TRACE) < 3000:
        TRACE.append((a, u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1), u.reg_read(UC_ARM_REG_R2), u.reg_read(UC_ARM_REG_R3)))
uc.hook_add(UC_HOOK_CODE, on_code, None, LO, HI)
def show(tag, uc):
    v = [u32(uc, STATE + 4*i) for i in range(8)]
    print('  %-28s ' % tag + ' '.join('%08X' % (x if x is not None else 0) for x in v))
done = {'v': False}
def on_pump(u, addr, size, user):
    if BUSY['v'] or done['v']: return
    done['v'] = True
    r = call_ctx(u, cpu, INIT); show('init -> %s' % (('%08X'%r) if r is not None else '?'), u)
    for extra in (False, True):
        TRACE.clear()
        u.mem_write(CFGB, build_cfg(1280, 720, 640, 1, 320, 240, extra))
        r = call_ctx(u, cpu, SETLAYERS, CFGB, 0)
        tag = 'setlayers(extra=%s) -> %s' % (extra, ('%08X'%r) if r is not None else '?')
        show(tag, u)
        if TRACE:
            print('    末尾: ' + ' '.join('%08X' % t[0] for t in TRACE[-6:]))
    print('  层表: ' + ' '.join('%08X' % (u32(u, LAYTAB+4*i) or 0) for i in range(8)))
uc.hook_add(UC_HOOK_CODE, on_pump, None, PUMP, PUMP)
deliver(uc, cpu)
cpu.timer_enable = True; cpu._stop_reason = ''
try: cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 200_000)
except UcError: pass
