# -*- coding: utf-8 -*-
# M3-C3: why does fetching 0x3C raise prefetch abort? check perms + fetch-unmapped hooks.
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import (UC_HOOK_CODE, UC_HOOK_INTR, UC_HOOK_MEM_FETCH_UNMAPPED,
                     UC_HOOK_MEM_UNMAPPED, UcError)
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_CPSR, UC_ARM_REG_SP
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True)
cpu.timer_enable = True; cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
for _ in range(200):
    r = core.run(max_ins=10_000, timeout_s=8.0)
    if getattr(core, 'unknown_intr', None) is not None: break
    if r['reason'] != 'count': break
uc = core.uc
print('regions covering 0x3C:')
for lo, hi, perm in uc.mem_regions():
    if lo <= 0x3C <= hi:
        print('   0x%08X-0x%08X perm=%d' % (lo, hi, perm))
fetch_hits = []
unmapped_hits = []
def on_fetch(u, access, address, size, value, user):
    fetch_hits.append((access, address & 0xFFFFFFFF, size))
    return False
def on_unmapped(u, access, address, size, value, user):
    unmapped_hits.append((access, address & 0xFFFFFFFF, size))
    return False
uc.hook_add(UC_HOOK_MEM_FETCH_UNMAPPED, on_fetch)
uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)
err = None
try:
    uc.emu_start(0x3C, 0, count=1)
except UcError as e:
    err = str(e)
print('emu_start(0x3C) err=%s' % err)
print('fetch_unmapped hits: %s' % fetch_hits)
print('unmapped hits: %s' % unmapped_hits)
print('mem_read(0x3C,4) ok? %s' % (bytes(uc.mem_read(0x3C,4)).hex(),))
