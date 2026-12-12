# -*- coding: utf-8 -*-
import sys, json, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import unicorn
from unicorn import Uc, UC_HOOK_CODE
from unicorn.arm_const import *

CODE = 0x10000000
LOOP = (0xEAFFFFFE).to_bytes(4, "little")

def probe(seq, label, count):
    """seq = list of (hex4bytes, note); returns r0..r3 + cpsr at end"""
    uc = Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
    uc.mem_map(CODE, 0x1000)
    blob = b"".join(bytes.fromhex(h) for h, _ in seq) + LOOP
    uc.mem_write(CODE, blob)
    uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
    err = None
    try:
        uc.emu_start(CODE, 0, count=count)
    except Exception as exc:
        err = str(exc)[:60]
    return uc, err

print("== 1) SCTLR 读/写 (p15 c1 c0 0) ==")
uc, err = probe([("100f11ee", "mrc p15,0,r0,c1,c0,0")], "sctlr", 1)
print("  mrc p15,0,r0,c1,c0,0 -> r0=0x%08X err=%s" % (uc.reg_read(UC_ARM_REG_R0), err))
# now write back with bit7 cleared, then read again
uc2 = Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
uc2.mem_map(CODE, 0x1000)
code = bytes.fromhex("100f11ee") + bytes.fromhex("0080e3c0")[:0]  # placeholder
seq = [("100f11ee", ""), ("0080e3c0", ""), ("100f11ee", ""), ("100f11ee", "")]
uc2.mem_write(CODE, b"".join(bytes.fromhex(h) for h, _ in seq) + LOOP)
uc2.reg_write(UC_ARM_REG_CPSR, 0x13|0xC0)
try:
    uc2.emu_start(CODE, 0, count=3)
except Exception as exc:
    print("  mcr p15,c1,c0,0 -> ", str(exc)[:70])
print("  after bic r0,#0x80 / 读回: r0=0x%08X" % uc2.reg_read(UC_ARM_REG_R0))

print()
print("== 2) cp15 c9 c1 0/1（TCM）==")
for label, enc in (("mrc p15,0,r0,c9,c1,0", "100f19ee"),
                   ("mcr p15,0,r0,c9,c1,0", "100f09ee"),
                   ("mrc p15,0,r0,c9,c1,1", "103f19ee"),
                   ("mcr p15,0,r0,c9,c1,1", "103f09ee")):
    uc, err = probe([(enc, "")], label, 3)
    print("  %-24s err=%s r0=0x%08X pc=0x%08X" % (label, err, uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_PC)))

print()
print("== 3) 写 CPSR 是否切换分组寄存器（SP 银行）==")
uc = Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
uc.mem_map(CODE, 0x1000)
uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
uc.reg_write(UC_ARM_REG_SP, 0x11110000)
uc.reg_write(UC_ARM_REG_CPSR, 0x12 | 0xC0)   # 切 IRQ 模式
print("  SVC 模式 SP=0x11110000 -> 切 IRQ 后读 SP = 0x%08X (期望银行分组=别的值)" % uc.reg_read(UC_ARM_REG_SP))
uc.reg_write(UC_ARM_REG_SP, 0x22220000)
uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
print("  IRQ SP=0x22220000 -> 切回 SVC 后读 SP = 0x%08X (期望 0x11110000)" % uc.reg_read(UC_ARM_REG_SP))

print()
print("== 4) msr cpsr_c,#0xdb 走指令是否真的换模式 ==")
uc = Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
uc.mem_map(CODE, 0x1000)
uc.mem_write(CODE, bytes.fromhex("dbf0a1e3")[:0] or bytes.fromhex("dbf031e3")[:0])  # noop
# msr cpsr_c,#0xdb  => e321f0db
uc.mem_write(CODE, bytes.fromhex("dbf021e3"[0:0] or "dbf021e3") if False else bytes.fromhex("dbf021e3")[::-1][::-1] + LOOP)
uc.mem_write(CODE, bytes.fromhex("dbf021e3")[::-1][::-1] + LOOP)
uc.mem_write(CODE, (0xE321F0DB).to_bytes(4, "little") + LOOP)
uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
uc.reg_write(UC_ARM_REG_SP, 0x33330000)
try:
    uc.emu_start(CODE, 0, count=1)
except Exception as exc:
    print("  err", str(exc)[:60])
print("  after msr cpsr_c,#0xdb: CPSR=0x%08X SP=0x%08X" % (uc.reg_read(UC_ARM_REG_CPSR), uc.reg_read(UC_ARM_REG_SP)))
