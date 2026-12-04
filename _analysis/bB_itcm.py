
# -*- coding: utf-8 -*-
"""B-10：C-Core 有自己的 ITCM 低端吗？

关键推理：0x022F753C 是**异常转储/崩溃打印**（存全部寄存器 + 读 cp15 c13/c6/c5/c3）。
SVC 号 0..3 会走到它 —— 说明 A9 那张向量表里 "小于 4" 就是「致命错误」。
C-Core 却一直发 SVC #3，那它期待的绝不是这张表。

两个核各有一块私有的低端内存（A9 与 ARM926 的 ITCM 不是同一块物理内存）。
本模拟器把两个核放在同一个地址空间里，于是 A9 的向量表把 C-Core 的盖住了。
验证办法：**不要**把 A9 的 0x0 页拷给 C-Core，看它自己会不会往 0x0 写向量。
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
    if hi <= 0x10000:                      # 低端 64 KB：**不拷贝**，留作 C-Core 自己的 ITCM
        continue
    try: uc.mem_map(lo, hi - lo)
    except Exception: continue
    try: uc.mem_write(lo, bytes(a9.mu.mem_read(lo, hi - lo)))
    except Exception: pass
for base, size in ((0x00000000, 0x00010000), (0x00100000, 0x00100000), (0x01000000, 0x00100000)):
    try: uc.mem_map(base, size)
    except Exception: pass
print("低端 0x0..0xFFFF 未拷贝（C-Core 私有 ITCM）", flush=True)

VW = {"n": 0, "first": None}
def on_vwrite(u, access, address, size, value, user):
    if address < 0x40:
        VW["n"] += 1
        if VW["first"] is None:
            VW["first"] = (u.reg_read(UC_ARM_REG_PC), address, value)
uc.hook_add(UC_HOOK_MEM_WRITE, on_vwrite, 1, 0, 0x0, 0x40)

SKIP = collections.Counter()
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
SVC = collections.Counter()
def on_intr(u, intno, user):
    SVC[intno] += 1
    pc = u.reg_read(UC_ARM_REG_PC)
    old = u.reg_read(UC_ARM_REG_CPSR)
    u.reg_write(UC_ARM_REG_CPSR, (old & ~0x1F) | 0x13 | 0xC0)
    try: u.reg_write(UC_ARM_REG_SPSR, old)
    except Exception: pass
    u.reg_write(UC_ARM_REG_LR, pc + 4)
    u.reg_write(UC_ARM_REG_PC, 0x08)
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
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def nreg():
    n = 0
    for i in range(0x13D):
        if rd(0x40006944 + i*12 + 8): n += 1
    return n

uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
uc.reg_write(UC_ARM_REG_SP, 0xC0008000)
pc = 0x02020100
t0 = time.time()
for rnd in range(120):
    GUARD[0] = None
    try:
        uc.emu_start(pc, 0, timeout=10_000_000, count=5_000)
        pc = uc.reg_read(UC_ARM_REG_PC); why = "count"
    except unicorn.UcError as e:
        pc = uc.reg_read(UC_ARM_REG_PC); why = str(e)[:36]
    if rnd % 5 == 0 or why != "count" or GUARD[0]:
        print("轮 %3d pc=0x%08X %-10s 向量区写=%d 登记=%d SVC=%d %s"
              % (rnd, pc, why, VW["n"], nreg(), sum(SVC.values()),
                 ("GUARD 0x%08X" % GUARD[0]) if GUARD[0] else ""), flush=True)
    if why != "count" or GUARD[0]:
        break
    if time.time() - t0 > 120: break
print()
print("C-Core 写 0x0..0x3F 次数: %d  首次: %r" % (VW["n"], VW["first"]))
print("SVC: %s" % (", ".join("0x%X x%d" % kv for kv in SVC.most_common(6)) or "无"))
print("0x0 前 8 字: %s" % " ".join("%08X" % (rd(4*i) or 0) for i in range(8)))
print("登记表项数: %d" % nreg())
