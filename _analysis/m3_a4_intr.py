# -*- coding: utf-8 -*-
# M3-A4: which situations actually produce UC_HOOK_INTR with intno != 2?
import sys, os, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from unicorn import (Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_INTR, UcError,
                     UC_HOOK_MEM_UNMAPPED, UC_HOOK_MEM_FETCH_UNMAPPED,
                     UC_HOOK_MEM_READ_UNMAPPED, UC_HOOK_MEM_WRITE_UNMAPPED)
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_CPSR
BASE = 0x100000
def case(name, words, refuse=True, count=4):
    uc = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    uc.mem_map(BASE, 0x4000)
    uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
    uc.reg_write(UC_ARM_REG_SP, BASE + 0x3000)
    uc.mem_write(BASE, b''.join(struct.pack('<I', w) for w in words))
    intr = []
    ref = []
    def on_intr(u, intno, user): intr.append(intno)
    def on_unmapped(u, access, address, size, value, user):
        ref.append((access, address & 0xFFFFFFFF))
        return False
    uc.hook_add(UC_HOOK_INTR, on_intr)
    if refuse:
        uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)
    err = None
    try:
        uc.emu_start(BASE, 0, count=count)
    except UcError as e:
        err = str(e)
    print('%-24s intr=%s refused=%s err=%s' % (name, intr, ref, err))
print('=== with an UNMAPPED hook that refuses ===')
case('fetch unmapped (branch)', [0xEA000FFF])
case('read unmapped', [0xE59F0004, 0xE1A00000])
case('write unmapped', [0xE50F0004, 0xE1A00000])
print('=== bkpt / smc ===')
case('bkpt', [0xE1200070], refuse=False)
case('smc', [0xE1600070], refuse=False)
