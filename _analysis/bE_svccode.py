
# -*- coding: utf-8 -*-
"""B-13：用 SVC=no-op 让 C-Core 把 ITCM 建起来，然后把它的 SVC 分派表与
「号<6」那条路 0x38F8 读出来并反汇编。"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
import unicorn
from unicorn import UC_HOOK_INSN_INVALID, UC_HOOK_INTR, UC_HOOK_MEM_UNMAPPED
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP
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
uc.hook_add(UC_HOOK_INSN_INVALID, lambda u, user: (u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_PC) + 4), True)[1])
TRIED=set()
def on_unmapped(u, access, address, size, value, user):
    page = address & ~0xFFF
    if page in TRIED or len(TRIED) > 20000: return False
    TRIED.add(page)
    try: u.mem_map(page, 0x1000)
    except Exception: pass
    return True
uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)
SV = collections.Counter()
def on_intr(u, intno, user):
    SV[intno] += 1
    pc = u.reg_read(UC_ARM_REG_PC)
    u.reg_write(UC_ARM_REG_R0, 0)
    u.reg_write(UC_ARM_REG_PC, pc + 4)
    return True
uc.hook_add(UC_HOOK_INTR, on_intr)
RANGES = ((0x0, 0x10000), (0x100000, 0x200000), (0x1000000, 0x1100000),
          (0x2000000, 0x300F000), (0x4000000, 0x40C00000), (0xC0000000, 0xC0010000))
G=[None]
def on_code(u, address, size, user):
    for lo, hi in RANGES:
        if lo <= address < hi: return
    G[0] = address; u.emu_stop()
uc.hook_add(unicorn.UC_HOOK_CODE, on_code)
uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0); uc.reg_write(UC_ARM_REG_SP, 0xC0008000)
pc = 0x02020100; total = 0
for rnd in range(40):
    G[0] = None
    try:
        uc.emu_start(pc, 0, timeout=20_000_000, count=10_000)
        total += 10_000; pc = uc.reg_read(UC_ARM_REG_PC); why = "count"
    except unicorn.UcError as e:
        pc = uc.reg_read(UC_ARM_REG_PC); why = str(e)[:34]
    if why != "count" or G[0]: break
print("跑了 %d 条, pc=0x%08X, SVC %d 次 %s" % (total, pc, sum(SV.values()),
      ", ".join("0x%X x%d" % kv for kv in SV.most_common(6))), flush=True)
def rd(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
print()
print("=== 向量表 0x00..0x3F ===")
for a in range(0, 0x40, 4):
    print("  %02X: %08X" % (a, rd(a) or 0))
print()
print("=== SVC 跳转表 0x37AC..0x37D8（6..0x10）===")
for n in range(0x0B):
    a = 0x37AC + 4*n
    print("  svc 0x%02X -> 0x%08X" % (n + 6, rd(a) or 0))
print()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for start, name in ((0x0377C, "SVC 入口"), (0x038F8, "号<6 的路径")):
    print("=== %s 0x%05X 反汇编 ===" % (name, start))
    try:
        raw = bytes(uc.mem_read(start, 0x70))
    except Exception as e:
        print("  读不到 %r" % (e,)); print(); continue
    for i in md.disasm(raw, start):
        print("  %05X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
    print()
