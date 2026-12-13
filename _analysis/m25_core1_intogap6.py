# -*- coding: utf-8 -*-
"""M26f：为什么真实 core1 实例里执行 0x3C 会 prefetch abort？（条件矩阵）"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
import unicorn
from unicorn import UC_HOOK_CODE, UC_HOOK_INTR, UC_HOOK_MEM_UNMAPPED
from unicorn.arm_const import *
IMGB = os.path.join(HERE, "p0_image.bin"); img = open(IMGB, "rb").read()
BASE = 0x02000000; LOW_SRC, LOW_LEN = 0x020D541C, 0x3DC0
SRC_BLK, SRC_LEN = 0x020DAC60, 0xD898

def build(map_dram=True, map_sram=True, map_low=True):
    uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
    uc.mem_map(BASE, len(img)); uc.mem_write(BASE, img)
    if map_low:
        uc.mem_map(0x00000000, 0x00010000)
        uc.mem_write(0x00000000, img[LOW_SRC - BASE: LOW_SRC - BASE + LOW_LEN])
    if map_sram:
        uc.mem_map(0x01000000, 0x00100000)
        uc.mem_write(0x01002400, img[SRC_BLK - BASE: SRC_BLK - BASE + SRC_LEN])
    uc.mem_map(0x00100000, 0x00100000)
    if map_dram:
        uc.mem_map(0x40000000, 0x00100000)
    return uc

def trial(label, entry=0x3C, cpsr=0x13|0xC0, sp=0x40080000, **kw):
    uc = build(**kw)
    seen, ev = [], []
    def on_code(u, a, s, user):
        seen.append(a)
        if len(seen) >= 8: u.emu_stop()
    def on_intr(u, intno, user):
        ev.append((intno, u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF))
        u.emu_stop(); return True
    def on_unmapped(u, acc, address, size, value, user):
        ev.append(("unmapped", acc, hex(address))); return False
    uc.hook_add(UC_HOOK_CODE, on_code)
    uc.hook_add(UC_HOOK_INTR, on_intr)
    uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)
    uc.reg_write(UC_ARM_REG_CPSR, cpsr)
    uc.reg_write(UC_ARM_REG_SP, sp)
    uc.reg_write(UC_ARM_REG_LR, 0x0203E1BC)
    try:
        uc.emu_start(entry, 0, timeout=3_000_000, count=40)
        err = None
    except Exception as exc:
        err = repr(exc)
    print("  %-34s -> 执行=%r 事件=%r err=%s"
          % (label, [hex(a) for a in seen], ev, err))

print("=== 条件矩阵（entry=0x3C）===")
trial("SVC模式 SP=DRAM(映射) 全映射")
trial("User模式 SP=DRAM(映射) 全映射", cpsr=0x10 | 0xC0)
trial("User模式 SP=0x40032E7C 全映射", cpsr=0x10 | 0xC0, sp=0x40032E7C)
trial("User模式 SP=0x40032E7C 无DRAM", cpsr=0x10 | 0xC0, sp=0x40032E7C, map_dram=False)
trial("SVC模式 低端不预映射", map_low=False)
print()
print("=== 若 0x3C 处内容为 0 会怎样（对照）===")
uc = build(); uc.mem_write(0x3C, b"\x00" * 0x40)
seen = []
uc.hook_add(UC_HOOK_CODE, lambda u, a, s, x: (seen.append(a), u.emu_stop() if len(seen) >= 4 else None))
uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0); uc.reg_write(UC_ARM_REG_SP, 0x40080000)
uc.emu_start(0x3C, 0, timeout=2_000_000, count=20)
print("  零字节区从 0x3C 起执行 = %r" % ([hex(a) for a in seen],))
