# -*- coding: utf-8 -*-
"""s1_dyn7: who polls GPIO 0xD0002120 (gpio bank 0xD0002100) during boot?"""
import sys, collections
sys.path.insert(0, ".")
from unicorn import UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1
from k3ii.engine.cpu import Cpu
IMG = open("_analysis/p0_image.bin", "rb").read()
MAX_INS = int(sys.argv[1]) if len(sys.argv) > 1 else 20000000
c = Cpu(IMG, mode="strict", with_devices=True)
c.timer_enable = True
seen = collections.Counter()
vals = collections.defaultdict(set)
first = {}
def hook(uc, access, address, size, value, user):
    pc = uc.reg_read(UC_ARM_REG_PC)
    lr = uc.reg_read(UC_ARM_REG_LR)
    r0 = uc.reg_read(UC_ARM_REG_R0)
    r1 = uc.reg_read(UC_ARM_REG_R1)
    try:
        v = int.from_bytes(bytes(uc.mem_read(address, size)), "little")
    except Exception:
        v = -1
    key = (pc, lr, address)
    seen[key] += 1
    vals[key].add(v)
    if key not in first:
        first[key] = (c.ins, r0, r1)
c.mu.hook_add(UC_HOOK_MEM_READ, hook, None, 0xD0002100, 0xD000219F)
st = c.run(max_ins=MAX_INS)
print("ins:", c.ins, "wfi:", c.wfi_count, "ticks:", c.timer_ticks)
for key, n in seen.most_common(30):
    pc, lr, addr = key
    ins0, r0, r1 = first[key]
    print("pc=0x%08X lr=0x%08X addr=0x%08X x%-5d first_ins=%d r0=0x%08X r1=0x%08X vals=%s" % (
        pc, lr, addr, n, ins0, r0, r1,
        [hex(v) for v in sorted(vals[key])[:8]]))