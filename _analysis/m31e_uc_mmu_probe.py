#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""m31e: 用合成环境弄清 Unicorn 2.1.4 的 MMU 取指判定 —— 这对解释 m31b/m31c 至关重要。

【E54 更正 · 2026-12-15 —— 本探针无效，不得再引用】
  本脚本把 DACR 设成 0xFFFFFFFF 并称「全 client」，但 0xFFFFFFFF 实际是**全 manager**（每个 domain=0b11）；
  manager 域跳过 AP/XN 检查，所以下面所有变体都会「执行了 0x0」，矩阵没有判别力。
  另外「AP=2（仅特权）」是误读：AP=2=URO_SRW（用户只读/特权读写），仅特权是 AP=1。
  正确的合成矩阵（DACR=0x5555FFFF：dom0-7 manager / dom8-15 client）与真核对照见 _analysis/m41_report.md / m41_armv7_perms.py。

问题：第二核在 prefetch abort 后（abort 模式 = 特权），取指 0x3764 仍然 prefetch abort。
ARM 语义上，AP=2（仅特权）不阻止特权模式的取指；XN=1 才会阻止一切取指。
必须先搞清 Unicorn 到底实现了哪一条，否则会把"模拟器限制"写成"硬件语义"。

做法：在干净 Unicorn 实例里搭最小页表（一个段描述符覆盖低 1MB），
用固件同款 SCTLR=0x00C5127F / TTBR=0x40000000 / DACR=0xFFFFFFFF 打开 MMU，
然后分别用特权模式和 User 模式去取指 VA 0x0，逐个变体记录结果。
"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import unicorn
from unicorn import UC_HOOK_CODE, UC_HOOK_INTR, UcError
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_PC, UC_ARM_REG_SP,
                               UC_ARM_REG_LR)

TTBR = 0x40000000
SCTLR = 0x00C5127F
CODE = 0x20000000
TARGET = 0x00000000
STACK = 0x20080000

# 代码桥（identity，MMU 开之前跑；MMU 开后靠 L1[0x200] 也 identity）
BOOT = [
    0xE3E00000,  # 0x00 mvn r0,#0
    0xEE030F10,  # 0x04 mcr p15,0,r0,c3,c0,0   DACR=0xFFFFFFFF
    0xE59F0010,  # 0x08 ldr r0,[pc,#0x10]      -> 0x20
    0xEE020F10,  # 0x0C mcr p15,0,r0,c2,c0,0   TTBR
    0xE59F000C,  # 0x10 ldr r0,[pc,#0x0C]      -> 0x24
    0xEE010F10,  # 0x14 mcr p15,0,r0,c1,c0,0   SCTLR
    0xE59F0008,  # 0x18 ldr r0,[pc,#0x08]      -> 0x28
    0xE1A0F000,  # 0x1C mov pc,r0              -> 取指 TARGET
    TTBR,        # 0x20
    SCTLR,       # 0x24
    TARGET,      # 0x28
]

def entry_section(pa, ap, xn, dom, c=1, b=1, tex=0):
    e = 0x2 | (pa & 0xFFF00000) | ((ap & 3) << 10) | ((dom & 0xF) << 5) | ((tex & 7) << 12)
    if c: e |= 0x8
    if b: e |= 0x4
    if xn: e |= 0x10
    return e

def one(tag, l1_0, user_mode=False, mmu=True, dacr_all=True):
    uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
    uc.mem_map(0x00000000, 0x1000)
    uc.mem_map(CODE, 0x1000)
    uc.mem_map(STACK, 0x1000)
    uc.mem_map(TTBR, 0x4000)
    # 目标代码：mov r0,#0x22 ; b .
    uc.mem_write(TARGET, (0xE3A00022).to_bytes(4, "little") + (0xEAFFFFFE).to_bytes(4, "little"))
    uc.mem_write(CODE, b"".join(w.to_bytes(4, "little") for w in BOOT))
    # 页表
    uc.mem_write(TTBR, l1_0.to_bytes(4, "little"))
    uc.mem_write(TTBR + 0x200 * 4, entry_section(CODE, 3, 0, 0).to_bytes(4, "little"))
    st = {"seq": [], "intr": []}

    def onc(u, address, size, user):
        st["seq"].append(address)
        if len(st["seq"]) > 40:
            u.emu_stop()

    def oni(u, intno, user):
        st["intr"].append((intno, u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
                           u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF))
        u.emu_stop()

    uc.hook_add(UC_HOOK_CODE, onc)
    uc.hook_add(UC_HOOK_INTR, oni)
    uc.reg_write(UC_ARM_REG_SP, STACK + 0x800)
    uc.reg_write(UC_ARM_REG_LR, 0)
    if not mmu:
        uc.reg_write(UC_ARM_REG_PC, TARGET)
        try:
            uc.emu_start(TARGET, TARGET + 8, count=3, timeout=2_000_000)
        except UcError as e:
            st["err"] = str(e)
        print("[%-28s] mmu=off seq=%r intr=%r" % (tag, [hex(a) for a in st["seq"][:4]], st["intr"]))
        return st
    # 跑到 0x1C（mov pc,r0）为止
    uc.reg_write(UC_ARM_REG_PC, CODE)
    try:
        uc.emu_start(CODE, CODE + 0x1C, count=20, timeout=2_000_000)
    except UcError as e:
        st["err"] = str(e)
        print("[%-28s] bootstrap 异常：%s" % (tag, e))
        return st
    if user_mode:
        uc.reg_write(UC_ARM_REG_CPSR, 0x10 | 0xC0)
    pc = uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
    st["seq"].append(pc)
    try:
        uc.emu_start(pc, 0xFFFFFFF0, count=8, timeout=2_000_000)
    except UcError as e:
        st["err"] = str(e)
    got0 = any(a == 0 for a in st["seq"])
    print("[%-28s] user=%-5s L1[0]=%08X %s seq=%r intr=%r err=%r"
          % (tag, user_mode, l1_0,
             "**执行了 0x0**" if got0 else "**取指 0x0 失败**",
             [hex(a) for a in st["seq"][-8:]], st["intr"][:2], st.get("err")))
    return st

print("=== Unicorn %s MMU 取指判定矩阵 ===" % unicorn.__version__)
one("无 MMU 对照（应执行 0x0）", 0, mmu=False)
one("AP=2 XN=1 dom8 特权", entry_section(0, 2, 1, 8))
one("AP=2 XN=0 dom8 特权", entry_section(0, 2, 0, 8))
one("AP=3 XN=1 dom8 特权", entry_section(0, 3, 1, 8))
one("AP=3 XN=0 dom8 特权", entry_section(0, 3, 0, 8))
one("AP=2 XN=1 dom0 特权", entry_section(0, 2, 1, 0))
one("AP=2 XN=0 dom0 特权", entry_section(0, 2, 0, 0))
one("AP=2 XN=1 dom8 USER", entry_section(0, 2, 1, 8), user_mode=True)
one("AP=3 XN=0 dom8 USER", entry_section(0, 3, 0, 8), user_mode=True)