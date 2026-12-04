
# -*- coding: utf-8 -*-
"""B-11：读出 C-Core 自己装的向量表并反汇编它的 SVC 入口。"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
import unicorn
from unicorn import (UC_HOOK_INSN_INVALID, UC_HOOK_MEM_UNMAPPED)
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_PC, UC_ARM_REG_SP
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
a9, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
ROM = (0x02000000, 0x0300F000); DRAM = (0x40000000, 0x40C00000)
uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
for b, e, p in a9.mu.mem_regions():
    size = e - b + 1
    if size > 0x2000000: continue
    lo, hi = b, e + 1
    if lo < ROM[1] and ROM[0] < hi: lo, hi = max(lo, ROM[0]), min(hi, ROM[1])
    elif DRAM[0] <= lo < DRAM[1]: hi = min(hi, DRAM[1])
    if hi <= 0x10000: continue
    try: uc.mem_map(lo, hi - lo)
    except Exception: continue
    try: uc.mem_write(lo, bytes(a9.mu.mem_read(lo, hi - lo)))
    except Exception: pass
for base, size in ((0x00000000, 0x00010000), (0x00100000, 0x00100000), (0x01000000, 0x00100000)):
    try: uc.mem_map(base, size)
    except Exception: pass
SW = collections.Counter()
def on_intr(u, intno, user):
    SW[intno] += 1
    if sum(SW.values()) > 3:      # 只用来让第一步跑完，第二次就停
        u.emu_stop()
    pc = u.reg_read(UC_ARM_REG_PC)
    old = u.reg_read(UC_ARM_REG_CPSR)
    u.reg_write(UC_ARM_REG_CPSR, (old & ~0x1F) | 0x13 | 0xC0)
    u.reg_write(UC_ARM_REG_PC, 0x08)
    return True
uc.hook_add(unicorn.UC_HOOK_INTR, on_intr)
uc.hook_add(UC_HOOK_INSN_INVALID, lambda u, user: (u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_PC) + 4), True)[1])
TRIED=set()
def on_unmapped(u, access, address, size, value, user):
    page = address & ~0xFFF
    if page in TRIED or len(TRIED) > 8000: return False
    TRIED.add(page)
    try: u.mem_map(page, 0x1000)
    except Exception: pass
    return True
uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)
uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0); uc.reg_write(UC_ARM_REG_SP, 0xC0008000)
try: uc.emu_start(0x02020100, 0, timeout=20_000_000, count=300_000)
except unicorn.UcError: pass
def rd(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
print("=== C-Core 自己装的向量表 0x00..0x3F ===")
for a in range(0, 0x40, 4):
    print("  %02X: %08X" % (a, rd(a) or 0))
print()
tgt = {}
for a in (0x20, 0x24, 0x28, 0x2C, 0x30, 0x34, 0x38):
    tgt[a] = rd(a)
print("=== 各向量落点 ===")
NAMES = {0x20:"Reset", 0x24:"Undef", 0x28:"SVC", 0x2C:"Prefetch", 0x30:"Data", 0x34:"IRQ", 0x38:"FIQ"}
for a, n in NAMES.items():
    t = tgt.get(a)
    print("  %-9s [%02X] = %s" % (n, a, ("0x%08X" % t) if t else "0（未设）"))
print()
sv = tgt.get(0x28)
if sv:
    print("=== SVC 入口 0x%08X 反汇编 ===" % sv)
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    raw = bytes(uc.mem_read(sv, 0x60))
    for i in md.disasm(raw, sv):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
