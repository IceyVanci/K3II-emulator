# -*- coding: utf-8 -*-
"""M26e：新鲜实例里单独验证「执行 0x3C 会不会 prefetch abort」。"""
import os, struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
import unicorn
from unicorn import UC_HOOK_CODE, UC_HOOK_INTR, UC_HOOK_MEM_UNMAPPED
from unicorn.arm_const import *

IMG = os.path.join(HERE, "p0_image.bin"); img = open(IMG, "rb").read()
BASE = 0x02000000
LOW_SRC, LOW_LEN = 0x020D541C, 0x3DC0

def fresh():
    uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
    uc.mem_map(BASE, len(img)); uc.mem_write(BASE, img)
    uc.mem_map(0x00000000, 0x00010000)
    uc.mem_write(0x00000000, img[LOW_SRC - BASE: LOW_SRC - BASE + LOW_LEN])
    uc.mem_map(0x00100000, 0x00100000)
    uc.mem_map(0x40000000, 0x00100000)
    uc.mem_map(0x01000000, 0x00100000)
    return uc

def try_run(entry, count, label):
    uc = fresh()
    seen, faults = [], []
    def on_code(u, a, s, user):
        seen.append(a)
        if len(seen) > 10: u.emu_stop()
    def on_intr(u, intno, user):
        faults.append((intno, u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF))
        u.emu_stop()
        return True
    def on_unmapped(u, access, address, size, value, user):
        faults.append(("unmapped", access, address))
        return False
    uc.hook_add(UC_HOOK_CODE, on_code)
    uc.hook_add(UC_HOOK_INTR, on_intr)
    uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)
    uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
    uc.reg_write(UC_ARM_REG_SP, 0x40080000)
    try:
        uc.emu_start(entry, 0, timeout=3_000_000, count=count)
        err = None
    except Exception as exc:
        err = repr(exc)
    print("  %-22s entry=0x%08X 执行=%r 异常=%r err=%s"
          % (label, entry, [hex(a) for a in seen], faults, err))

print("=== 新鲜实例：0x0..0x3DBF 已按 init#00 填好，SP=0x40080000 ===")
for e, n in ((0x3C, 8), (0x40, 8), (0x1000, 8), (0x0, 8)):
    try_run(e, n, "entry")

print("\n=== 指令字确认 ===")
for a in (0x3C, 0x40, 0x44):
    w = struct.unpack_from("<I", img, LOW_SRC - BASE + a)[0]
    print("  0x%08X: %08X" % (a, w))

print("\n=== 如果 0x3C 之前先执行 0x0（向量表）呢 ===")
try_run(0x0, 8, "vector0")
