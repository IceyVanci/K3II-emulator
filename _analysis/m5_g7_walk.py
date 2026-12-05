# -*- coding: utf-8 -*-
# M5-G7：drv_upload 校验段的**逐指令现场**（以观测为准，不靠静态猜测）
import sys, os, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import *
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
STUB = SCRATCH + 0x7FF0; SENT = SCRATCH + 0x4000
DRV = 0x024F41A8; LO = 0x024F4240; HI = 0x024F42A4; CMPF = 0x02712C44
OBJ67_18 = 0x40BBDBC8; SIB = 0x40B62868
REGS = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4,
        UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9,
        UC_ARM_REG_R10, UC_ARM_REG_R11, UC_ARM_REG_R12, UC_ARM_REG_SP, UC_ARM_REG_LR,
        UC_ARM_REG_PC, UC_ARM_REG_CPSR]
def u32(uc, a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),'little')
    except Exception: return None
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
uc.mem_write(OBJ67_18, SIB.to_bytes(4,'little'))
seq = []
def on_drv(u, a, size, user):
    seq.append(('ENTRY', u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1), u.reg_read(UC_ARM_REG_R2), u.reg_read(UC_ARM_REG_R3)))
def on_code(u, a, size, user):
    seq.append((a, u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1), u.reg_read(UC_ARM_REG_R2), u.reg_read(UC_ARM_REG_R3)))
def on_cmp(u, a, size, user):
    seq.append(('CMP', u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1), u.reg_read(UC_ARM_REG_LR), 0))
uc.hook_add(UC_HOOK_CODE, on_drv, None, DRV, DRV)
uc.hook_add(UC_HOOK_CODE, on_code, None, LO, HI)
uc.hook_add(UC_HOOK_CODE, on_cmp, None, CMPF, CMPF)
deliver(uc, cpu)
cpu.timer_enable = True; cpu._stop_reason = ''
try: cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 300_000)
except UcError: pass
print('序列长度 %d' % len(seq))
for row in seq[:60]:
    if row[0] == 'ENTRY':
        print('  ENTRY r0=%08X r1=%08X r2=%d r3=%08X' % (row[1], row[2], row[3], row[4]))
    elif row[0] == 'CMP':
        print('  CMP  r0=%08X r1=%08X lr=%08X' % (row[1], row[2], row[3]))
    else:
        print('  %08X r0=%08X r1=%08X r2=%08X r3=%08X' % row)
