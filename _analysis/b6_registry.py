
# -*- coding: utf-8 -*-
"""B-6：把 C-Core 的资源登记表整表读出来（目标：拿到按键那 8 个 id 的实测值）。"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
import unicorn
from unicorn import (UC_HOOK_CODE, UC_HOOK_INSN_INVALID, UC_HOOK_INTR,
                     UC_HOOK_MEM_UNMAPPED, UC_HOOK_MEM_WRITE)
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_R0, UC_ARM_REG_SP)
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
    try: uc.mem_map(lo, hi - lo)
    except Exception: continue
    try: uc.mem_write(lo, bytes(a9.mu.mem_read(lo, hi - lo)))
    except Exception: pass
for base, size in ((0x00010000, 0x000F0000), (0x00100000, 0x00100000), (0x01000000, 0x00100000)):
    try: uc.mem_map(base, size)
    except Exception: pass

def on_invalid(u, user):
    pc = u.reg_read(UC_ARM_REG_PC)
    u.reg_write(UC_ARM_REG_PC, pc + 4); return True
uc.hook_add(UC_HOOK_INSN_INVALID, on_invalid)
TRIED = set()
def on_unmapped(u, access, address, size, value, user):
    page = address & ~0xFFF
    if page in TRIED or len(TRIED) > 20000: return False
    TRIED.add(page)
    try: u.mem_map(page, 0x1000)
    except Exception: pass
    return True
uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)
SVC = collections.Counter()
def on_intr(u, intno, user):
    pc = u.reg_read(UC_ARM_REG_PC)
    try: w = int.from_bytes(bytes(u.mem_read(pc, 4)), "little")
    except Exception: w = 0
    SVC[w & 0xFFFFFF] += 1
    u.reg_write(UC_ARM_REG_R0, 0)
    u.reg_write(UC_ARM_REG_PC, pc + 4)
    return True
uc.hook_add(UC_HOOK_INTR, on_intr)
RANGES = ((0x0, 0x10000), (0x100000, 0x200000), (0x1000000, 0x1100000),
          (0x2000000, 0x300F000), (0x4000000, 0x40C00000), (0xC0000000, 0xC0010000))
GUARD = [None]
def on_code(u, address, size, user):
    for lo, hi in RANGES:
        if lo <= address < hi: return
    GUARD[0] = address; u.emu_stop()
uc.hook_add(UC_HOOK_CODE, on_code)

def rd(a):
    try: return int.from_bytes(bytes(uc.mem_read(a, 4)), "little")
    except Exception: return None
def rows():
    out = []
    for i in range(0x13D):
        o = rd(0x40006944 + i*12 + 8)
        if o: out.append(i)
    return out

uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
uc.reg_write(UC_ARM_REG_SP, 0xC0008000)
pc = 0x02020100
TOTAL = 0; t0 = time.time()
WANT = (0x31, 0x32, 0x33, 0x42, 0x8F, 0x90, 0x91, 0xA0, 0xA1, 0x138)
for rnd in range(400):
    GUARD[0] = None
    try:
        uc.emu_start(pc, 0, timeout=20_000_000, count=10_000)
        TOTAL += 10_000; pc = uc.reg_read(UC_ARM_REG_PC); why = "count"
    except unicorn.UcError as e:
        pc = uc.reg_read(UC_ARM_REG_PC); why = str(e)[:40]
    have = set(rows())
    if why != "count" or GUARD[0]:
        print("停在 rnd=%d pc=0x%08X why=%s guard=%s 共登记 %d 项"
              % (rnd, pc, why, GUARD[0], len(have)), flush=True); break
    if set(WANT) <= have:
        print("目标 id 全部登记，停在 rnd=%d 累计 %d 条" % (rnd, TOTAL), flush=True); break
    if rnd % 20 == 0:
        print("  rnd=%3d pc=0x%08X 已登记 %d 项 累计 %d 条 %.0fs" % (rnd, pc, len(have), TOTAL, time.time()-t0), flush=True)
    if time.time() - t0 > 260:
        print("时间到 rnd=%d 累计 %d 条" % (rnd, TOTAL), flush=True); break

ids = rows()
print()
print("=== 全表 %d 项写入 _analysis/b6_registry.txt ===" % len(ids))
with open(os.path.join(here, "b6_registry.txt"), "w", encoding="utf-8") as f:
    f.write("# C-Core 资源登记表（0x40006944, 12 字节/项）\n")
    f.write("# id  obj  +0x10(数据寄存器)  +0x24(掩码)  +0x2C(自报 id)\n")
    for i in ids:
        o = rd(0x40006944 + i*12 + 8)
        f.write("0x%03X 0x%08X 0x%08X 0x%08X 0x%X\n"
                % (i, o, rd(o+0x10) or 0, rd(o+0x24) or 0, rd(o+0x2C) or 0))
print()
print("=== 按键相关 id ===")
for i in WANT:
    if i in ids:
        o = rd(0x40006944 + i*12 + 8)
        print("  id 0x%03X 实测: 地址 0x%08X 掩码 0x%08X  [实测]" % (i, rd(o+0x10) or 0, rd(o+0x24) or 0))
    else:
        print("  id 0x%03X 未登记" % i)
print()
print("SVC %d 次 %s" % (sum(SVC.values()), ", ".join("0x%X x%d" % kv for kv in SVC.most_common(4))))
