# -*- coding: utf-8 -*-
"""M26r：最小复现（不依赖本项目代码）——"先执行过零页、再写码、再取指"。"""
import struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import unicorn
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import *

def uc_new():
    uc = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    uc.mem_map(0x00000000, 0x00010000)
    uc.mem_map(0x00100000, 0x00010000)
    uc.mem_map(0x40000000, 0x00100000)
    uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
    uc.reg_write(UC_ARM_REG_SP, 0x40080000)
    return uc

def run(uc, entry, count, label):
    seen = []
    h = uc.hook_add(UC_HOOK_CODE, lambda u, a, s, x: (seen.append(a), u.emu_stop() if len(seen) >= count else None))
    try:
        uc.emu_start(entry, 0, timeout=1_000_000, count=count); err = ""
    except Exception as exc:
        err = " ERR=%r" % (exc,)
    uc.hook_del(h)
    pc = uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
    print("  %-46s entry=0x%08X 执行=%r PC=0x%08X%s" % (label, entry, [hex(a) for a in seen], pc, err))
    return pc

# 目标代码：mov r0,#1 ; b .  (两字)
CODE = struct.pack("<II", 0xE3A00001, 0xEAFFFFFE)

print("=== 用例 1：先执行零页 → API 写码 → 再执行 ===")
uc = uc_new()
run(uc, 0x100, 1, "① 零页 0x100 执行一条（andeq）")
uc.mem_write(0x100, CODE)
print("   写入后 bytes=%s" % bytes(uc.mem_read(0x100, 8)).hex())
run(uc, 0x100, 2, "② 写码后执行 0x100")

print("\n=== 用例 2：零页不预先执行 → 先写码 → 执行 ===")
uc = uc_new()
uc.mem_write(0x100, CODE)
run(uc, 0x100, 2, "① 直接写码再执行 0x100")

print("\n=== 用例 3：新页（0x2000，从未取指）先写码再执行 ===")
uc = uc_new()
uc.mem_write(0x2000, CODE)
run(uc, 0x2000, 2, "① 0x2000 写码再执行")

print("\n=== 用例 4：guest 方式写码（用另一段代码搬运）再到 0x3000 执行 ===")
uc = uc_new()
# 在 0x0200 放一段搬运程序：把 0x40000000 处的 8 字节拷到 0x3000，然后死循环
uc.mem_write(0x40000000, CODE)
MOV = struct.pack("<IIIIIIII",
    0xE59F0014,  # 0x200: ldr r0, [pc, #0x14]  -> 0x21C (src)
    0xE59F1014,  # 0x204: ldr r1, [pc, #0x14]  -> 0x220 (dst)
    0xE4902004,  # 0x208: ldr r2, [r0], #4
    0xE4812004,  # 0x20C: str r2, [r1], #4
    0xE4902004,  # 0x210: ldr r2, [r0], #4
    0xE4812004,  # 0x214: str r2, [r1], #4
    0xEAFFFFFE,  # 0x218: b .
    0x40000000)  # 0x21C: src
uc.mem_write(0x200, MOV + struct.pack("<I", 0x3000))
run(uc, 0x200, 8, "① 执行搬运（写 0x3000）")
print("   0x3000 bytes=%s" % bytes(uc.mem_read(0x3000, 8)).hex())
run(uc, 0x3000, 2, "② 执行 guest 写的 0x3000")

print("\n=== 用例 5：同用例 1，但先 ctl_flush_tb ===")
uc = uc_new()
run(uc, 0x100, 1, "① 零页执行一条")
uc.mem_write(0x100, CODE)
uc.ctl_flush_tb()
run(uc, 0x100, 2, "② flush 后执行 0x100")
