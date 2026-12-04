
# -*- coding: utf-8 -*-
"""B-16：C-Core 把开关服务建起来之后，直接用它的真代码折叠 S1。

路线：
  1) SVC 直投分派（§78）跑 C-Core，直到 CSwitchService init 被调用；
  2) 在 init 入口抓 r0 = this（CSwitchService 对象）；
  3) 给 0xD000200C 的 bit4 置 1（资源 0x42 = S1，实测掩码 0x10）；
  4) 在 C-Core 实例里调 0x0209C720(this, 3)（只更新快门半按快路径）；
  5) 读 [[this+0x80]+5] 的 bit4。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
import unicorn
from unicorn import (UC_HOOK_CODE, UC_HOOK_INSN_INVALID, UC_HOOK_INTR,
                     UC_HOOK_MEM_UNMAPPED)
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
for base, size in ((0x00000000, 0x00010000), (0x00100000, 0x00100000),
                   (0x01000000, 0x00100000), (0x0D000000, 0x00010000)):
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
    target = 0x020B4EC4 if 0 <= intno <= 5 else None
    if target is None and 6 <= intno <= 0x10:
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

CAP = {}
def on_code(u, address, size, user):
    if address in (0x0209C210, 0x0209BDE4) and address not in CAP:
        CAP[address] = u.reg_read(UC_ARM_REG_R0)
uc.hook_add(UC_HOOK_CODE, on_code)
uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0); uc.reg_write(UC_ARM_REG_SP, 0xC0008000)
pc = 0x02020100
for rnd in range(60):
    try:
        uc.emu_start(pc, 0, timeout=20_000_000, count=10_000)
        pc = uc.reg_read(UC_ARM_REG_PC)
    except unicorn.UcError:
        break
    if len(CAP) >= 2:
        break
print("构造器返回: %s" % {("0x%08X" % k): ("0x%08X" % v) for k, v in CAP.items()})
sw = CAP.get(0x0209C210)
if not sw:
    print("没拿到 CSwitchService 对象，退出"); sys.exit(0)
r32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
r8  = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")
print("CSwitchService this = 0x%08X" % sw)
print("  +0x18(资源0x42)=0x%08X  +0x80(状态指针)=0x%08X  +0xA0=0x%08X"
      % (r32(sw+0x18), r32(sw+0x80), r32(sw+0xA0)))
res = r32(sw+0x18)
if res:
    print("  资源对象 0x%08X: +0x10=0x%08X +0x24=0x%08X" % (res, r32(res+0x10), r32(res+0x24)))
print()
SPIN = 0x0D000FF0
uc.mem_write(SPIN, (0xEAFFFFFE).to_bytes(4, "little"))
def call(fn, args, limit=200_000):
    done = {"ok": False}
    def h(u, address, size, user):
        if address == SPIN:
            done["ok"] = True; u.emu_stop()
    hh = u = uc.hook_add(UC_HOOK_CODE, h)
    lr0 = uc.reg_read(UC_ARM_REG_LR); sp0 = uc.reg_read(UC_ARM_REG_SP)
    cpsr0 = uc.reg_read(UC_ARM_REG_CPSR)
    uc.reg_write(UC_ARM_REG_LR, SPIN); uc.reg_write(UC_ARM_REG_SP, 0xC0008000)
    uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
    for i, a in enumerate(args[:4]):
        uc.reg_write(UC_ARM_REG_R0 + i, a)
    try: uc.emu_start(fn, 0, timeout=20_000_000, count=limit)
    except unicorn.UcError as e: pass
    uc.hook_del(hh)
    uc.reg_write(UC_ARM_REG_CPSR, cpsr0); uc.reg_write(UC_ARM_REG_SP, sp0); uc.reg_write(UC_ARM_REG_LR, lr0)
    return done["ok"]
st = r32(sw + 0x80)
print("状态缓冲 = 0x%08X" % st)
for lvl in (0, 1, 0, 1):
    v = r32(0xD000200C)
    v = (v | 0x10) if lvl else (v & ~0x10 & 0xFFFFFFFF)
    uc.mem_write(0xD000200C, v.to_bytes(4, "little"))
    ok = call(0x0209C720, [sw, 3])
    b5 = r8(st + 5) if st else None
    print("  S1 电平=%d -> 0x0209C720(obj,3) 返回=%s status[5]=%s bit4=%s"
          % (lvl, ok, ("0x%02X" % b5) if b5 is not None else "--",
             ((b5 >> 4) & 1) if b5 is not None else "--"))
