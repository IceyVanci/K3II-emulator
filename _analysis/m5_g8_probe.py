# -*- coding: utf-8 -*-
# M5-G8：0x02712C44(x, n) 到底算什么 —— 直接喂一串数看返回值
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import *
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
STUB = SCRATCH + 0x7FF0
FN = 0x02712C44
REGS = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4,
        UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9,
        UC_ARM_REG_R10, UC_ARM_REG_R11, UC_ARM_REG_R12, UC_ARM_REG_SP, UC_ARM_REG_LR,
        UC_ARM_REG_PC, UC_ARM_REG_CPSR]
cpu,_ = S.restore(open(IMG,'rb').read(), S.read(SNAP), mode='strict', with_devices=True)
uc = cpu.mu; cpu.timer_enable = False
try: uc.mem_read(SCRATCH,4)
except Exception: uc.mem_map(SCRATCH, SCRATCH_SZ)
uc.mem_write(STUB, (0xEAFFFFFE).to_bytes(4,'little'))
STOP = {'why': ''}
def on_code(u, a, size, user):
    if a == STUB:
        STOP['why'] = 'stub'; u.emu_stop()
h = uc.hook_add(UC_HOOK_CODE, on_code)
def call(x, n, limit=20000):
    saved = [uc.reg_read(r) for r in REGS]
    STOP['why'] = ''
    uc.reg_write(UC_ARM_REG_LR, STUB)
    uc.reg_write(UC_ARM_REG_R0, x); uc.reg_write(UC_ARM_REG_R1, n)
    uc.reg_write(UC_ARM_REG_R2, 0); uc.reg_write(UC_ARM_REG_R3, 0)
    ins0 = cpu.ins
    err = ''
    try: cpu.run(entry=FN, max_ins=cpu.ins + limit)
    except UcError as e: err = str(e)
    r = uc.reg_read(UC_ARM_REG_R0)
    for rr, vv in zip(REGS, saved): uc.reg_write(rr, vv)
    cpu._stop_reason = ''
    return r, STOP['why'], cpu.ins - ins0, err
print(' x          n    -> 返回       退出      条数    错误')
for x, n in ((0,2),(1,2),(4,2),(0x10,2),(0x20,2),(0x40,2),(0xF0,2),(0x100,2),(0x140,2),
            (0x500,2),(0x2D0,2),(0x1000,2),(0x10000,2),(0x40000000,2),
            (0x500,1),(0x500,4),(0x500,0x10)):
    r, why, ins, err = call(x, n)
    print('  %08X  %3d -> %08X   %-6s %5d   %s' % (x, n, r & 0xFFFFFFFF, why, ins, err))
uc.hook_del(h)
