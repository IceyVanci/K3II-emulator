# -*- coding: utf-8 -*-
# M5-G4：在 0x024F4298 处打印 cmp 的两个操作数（补能力+改描述符之后）
import sys, os, struct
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
CAP = 0x4041E8D0; OBJ67_18 = 0x40BBDBC8; SIB = 0x40B62868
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
def deliver(uc, cpu, handle, bit):
    saved = [uc.reg_read(r) for r in REGS]
    c0 = uc.reg_read(UC_ARM_REG_CPSR)
    cpu._pending_irq=None; cpu._irq_due=False; cpu._due_irq=None; cpu._wfi_resume=None
    t0 = cpu.timer_enable; cpu.timer_enable = False
    uc.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
    uc.reg_write(UC_ARM_REG_LR, SENT); uc.reg_write(UC_ARM_REG_SP, SCRATCH + 0x3000)
    uc.reg_write(UC_ARM_REG_R0, handle); uc.reg_write(UC_ARM_REG_R1, bit)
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
armed = {'n':0}
def on_pump(u, addr, size, user):
    if BUSY['v'] or armed['n'] >= 1: return
    armed['n'] += 1
    call_ctx(u, cpu, INIT, 0, 0)
    call_ctx(u, cpu, SETMODE, 0, CFG)
def on_drv(u, a, size, user):
    r0 = u.reg_read(UC_ARM_REG_R0); r1 = u.reg_read(UC_ARM_REG_R1)
    triple = int.from_bytes(bytes(u.mem_read(r1,4)),'little')
    u.mem_write(triple + 8, (240).to_bytes(4,'little'))
    u.mem_write(triple + 0xC, (240).to_bytes(4,'little'))
    u.mem_write(r0 + 0x10, (0).to_bytes(4,'little'))
    print('drv 入口 r0=%08X r1=%08X triple=%08X' % (r0, r1, triple))
    print('  desc[0]=%08X [4]=%08X [8]=%08X [0xC]=%08X [0x10]=%08X' % tuple(u32(u, r0+i) for i in (0,4,8,0xC,0x10)))
def on_cmp(u, a, size, user):
    r1 = u.reg_read(UC_ARM_REG_R1); r2 = u.reg_read(UC_ARM_REG_R2)
    r8 = u.reg_read(UC_ARM_REG_R8); fp = u.reg_read(UC_ARM_REG_R10)
    print('  0x024F4298 cmp: r1=%08X r2=%08X  (r8=%08X [8]=%08X [0x10]=%08X, fp=%08X [0]=%08X [4]=%08X)' %
          (r1, r2, r8, u32(u, r8+8), u32(u, r8+0x10), fp, u32(u, fp), u32(u, fp+4)))
uc.hook_add(UC_HOOK_CODE, on_pump, None, PUMP, PUMP)
uc.hook_add(UC_HOOK_CODE, on_drv, None, DRV, DRV)
uc.hook_add(UC_HOOK_CODE, on_cmp, None, 0x024F4298, 0x024F4298)
deliver(uc, cpu, 107, 0x01)
cpu.timer_enable = True; cpu._stop_reason = ''
try: cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 400_000)
except UcError: pass
print('末态 能力=%08X/%08X' % (u32(uc, 0x4041E8D0), u32(uc, 0x4041E8D4)))
