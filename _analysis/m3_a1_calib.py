# -*- coding: utf-8 -*-
# M3-A1: calibrate unicorn UC_HOOK_INTR intno semantics.
import sys, os, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from unicorn import (Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_INTR, UcError)
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_CPSR
BASE = 0x100000
def make():
    uc = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    uc.mem_map(BASE, 0x4000)
    uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
    uc.reg_write(UC_ARM_REG_SP, BASE + 0x3000)
    return uc
def run_case(name, words, count=4):
    uc = make()
    uc.mem_write(BASE, b''.join(struct.pack('<I', w) for w in words))
    hits = []
    def on_intr(u, intno, user):
        hits.append((intno, u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF))
    uc.hook_add(UC_HOOK_INTR, on_intr)
    err = None
    try:
        uc.emu_start(BASE, 0, count=count)
    except UcError as e:
        err = str(e)
    print('%-24s intr=%s err=%s final_pc=0x%08X' % (name, hits, err, uc.reg_read(UC_ARM_REG_PC)))
print('=== intno calibration ===')
run_case('nop; nop', [0xE1A00000, 0xE1A00000, 0xE1A00000])
run_case('svc #5', [0xEF000005, 0xE1A00000])
run_case('svc #0', [0xEF000000, 0xE1A00000])
run_case('udf', [0xE7F000F0, 0xE1A00000])
run_case('all-ones word', [0xFFFFFFFF, 0xE1A00000])
run_case('branch far', [0xEA000FFF, 0xE1A00000])
run_case('branch to 0x0', [0xEAFFFFDC, 0xE1A00000])
