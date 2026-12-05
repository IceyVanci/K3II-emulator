# -*- coding: utf-8 -*-
# M3-B1: extend the intno calibration table.
import sys, os, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from unicorn import (Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_INTR, UcError,
                     UC_HOOK_MEM_UNMAPPED, UC_HOOK_INSN_INVALID)
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_CPSR
BASE = 0x100000
def case(name, words, count=6, thumb=False):
    uc = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    uc.mem_map(BASE, 0x4000)
    cpsr = 0x13 | 0xC0
    if thumb: cpsr |= 0x20
    uc.reg_write(UC_ARM_REG_CPSR, cpsr)
    uc.reg_write(UC_ARM_REG_SP, BASE + 0x3000)
    uc.mem_write(BASE, b''.join(struct.pack('<I', w) for w in words))
    intr = []
    def on_intr(u, intno, user): intr.append(intno)
    def on_inv(u, user):
        u.reg_write(UC_ARM_REG_PC, (u.reg_read(UC_ARM_REG_PC) + 4) & ~3)
        return True
    def on_un(u, access, address, size, value, user): return True
    uc.hook_add(UC_HOOK_INTR, on_intr)
    uc.hook_add(UC_HOOK_INSN_INVALID, on_inv)
    uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_un)
    err = None
    try:
        uc.emu_start(BASE, 0, count=count)
    except UcError as e:
        err = str(e)
    print('%-26s intr=%-8s err=%s' % (name, intr, err))
print('=== more instructions ===')
case('mcr p14 (no coproc)', [0xEE000E10, 0xE1A00000])
case('eret', [0xE160006E, 0xE1A00000])
case('cpsie i', [0xF1080080, 0xE1A00000])
case('ldrex', [0xE1910F9F, 0xE1A00000])
case('clrex', [0xF57FF01F, 0xE1A00000])
case('svc in Thumb (0xDF05)', [0x0000DF05, 0x0000BF00], thumb=True)
case('udf in Thumb', [0x0000DE00, 0x0000BF00], thumb=True)
case('bkpt in Thumb', [0x0000BE00, 0x0000BF00], thumb=True)
