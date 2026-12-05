# -*- coding: utf-8 -*-
# M3-A3: does UC_HOOK_INSN_INVALID also fire UC_HOOK_INTR (with some intno)?
import sys, os, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from unicorn import (Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_INTR, UcError,
                     UC_HOOK_INSN_INVALID, UC_HOOK_MEM_UNMAPPED)
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_CPSR
BASE = 0x100000
def case(name, words, install_invalid=True, count=6):
    uc = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    uc.mem_map(BASE, 0x4000)
    uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
    uc.reg_write(UC_ARM_REG_SP, BASE + 0x3000)
    uc.mem_write(BASE, b''.join(struct.pack('<I', w) for w in words))
    intr = []
    inval = []
    def on_intr(u, intno, user): intr.append(intno)
    def on_inv(u, user):
        inval.append(u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF)
        u.reg_write(UC_ARM_REG_PC, (u.reg_read(UC_ARM_REG_PC) + 4) & 0xFFFFFFFF)
        return True
    uc.hook_add(UC_HOOK_INTR, on_intr)
    if install_invalid:
        uc.hook_add(UC_HOOK_INSN_INVALID, on_inv)
    err = None
    try:
        uc.emu_start(BASE, 0, count=count)
    except UcError as e:
        err = str(e)
    print('%-22s intr=%s invalid=%s err=%s' % (name, intr, inval, err))
print('=== with INSN_INVALID hook installed ===')
case('udf then nops', [0xE7F000F0, 0xE1A00000, 0xE1A00000])
case('all-ones then nops', [0xFFFFFFFF, 0xE1A00000])
print('=== without the hook (control) ===')
case('udf (no hook)', [0xE7F000F0, 0xE1A00000], install_invalid=False)
