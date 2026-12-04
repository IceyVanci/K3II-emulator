
# -*- coding: utf-8 -*-
"""B-15：SVC 直投分派跑通之后，C-Core 会不会把开关服务建起来并开始采样？

看点（全部是已定位的真实地址）：
  0x0209BDE4  CMatrixSwitchService 构造器
  0x0209C02C  poll（遍历 3 组）
  0x0209BFE8  sample(group) —— 里面 bl 0x010026D8（缺失段里的开关读取）
  0x0209C720  CSwitchService 折叠
  0x0209CC60  发送到设备 0x13A
  0x01002400  C-Core 的 SRAM 代码块（memcpy 目标）
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
import unicorn
from unicorn import (UC_HOOK_CODE, UC_HOOK_INSN_INVALID, UC_HOOK_INTR,
                     UC_HOOK_MEM_UNMAPPED, UC_HOOK_MEM_WRITE)
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_SPSR)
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
TRIED = set()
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
    target = None
    if 0 <= intno <= 5:
        target = 0x020B4EC4
    elif 6 <= intno <= 0x10:
        try: target = int.from_bytes(bytes(u.mem_read(0x37AC + (intno - 6) * 4, 4)), "little")
        except Exception: target = None
    if target:
        old = u.reg_read(UC_ARM_REG_CPSR)
        u.reg_write(UC_ARM_REG_CPSR, (old & ~0x1F) | 0x13 | 0xC0)
        try: u.reg_write(UC_ARM_REG_SPSR, old)
        except Exception: pass
        u.reg_write(UC_ARM_REG_LR, pc + 4)
        u.reg_write(UC_ARM_REG_PC, target)
        return True
    u.reg_write(UC_ARM_REG_R0, 0); u.reg_write(UC_ARM_REG_PC, pc + 4)
    return True
uc.hook_add(UC_HOOK_INTR, on_intr)
KEY = {0x0209BDE4: "CMatrixSwitchService 构造", 0x0209C02C: "poll",
       0x0209BFE8: "sample", 0x0209C720: "折叠", 0x0209CC60: "发送到 0x13A",
       0x010026D8: "开关读取(缺失段)", 0x0209C210: "CSwitchService init"}
HITS = collections.Counter()
def on_code(u, address, size, user):
    n = KEY.get(address)
    if n: HITS[n] += 1
uc.hook_add(UC_HOOK_CODE, on_code)
uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0); uc.reg_write(UC_ARM_REG_SP, 0xC0008000)
pc = 0x02020100; total = 0; t0 = time.time()
for rnd in range(200):
    try:
        uc.emu_start(pc, 0, timeout=20_000_000, count=10_000)
        total += 10_000; pc = uc.reg_read(UC_ARM_REG_PC); why = "count"
    except unicorn.UcError as e:
        pc = uc.reg_read(UC_ARM_REG_PC); why = str(e)[:40]
    if rnd % 20 == 0:
        print("  rnd=%3d pc=0x%08X %-8s 累计 %d 条 SVC %d 命中 %s %.0fs"
              % (rnd, pc, why, total, sum(SV.values()), dict(HITS), time.time()-t0), flush=True)
    if why != "count": break
    if time.time() - t0 > 300: break
    if HITS.get("发送到 0x13A"): break
print()
print("累计 ~%d 条 ; SVC %s" % (total, ", ".join("0x%X x%d" % kv for kv in SV.most_common(8))))
print("开关链命中: %s" % (dict(HITS) or "无"))
def rd(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
print("SRAM 0x01002400 前 8 字: %s" % " ".join("%08X" % (rd(0x01002400+4*i) or 0) for i in range(8)))
n = sum(1 for i in range(0x13D) if rd(0x40006944+i*12+8))
print("资源登记项数: %d" % n)
