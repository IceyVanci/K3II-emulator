
# -*- coding: utf-8 -*-
"""E-14：这套 unicorn 能不能执行 VFP 指令？

线索：上下文切换函数 0x0213D20C 里全是 vld1.32 / vst1.32 / vldmia {s0..s3}。
如果模拟器不支持 VFP，那么"切换任务"这一步永远走不完 —— 这能一举解释
86 个任务叫不醒、显示控制器 0 次写。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import unicorn
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_PC
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
BASE = 0x00100000
uc.mem_map(BASE, 0x1000)

SAMPLES = [
    ("vadd.f32 s0,s0,s0", 0xEE300A00),
    ("vldr s0,[r0]",      0xED900A00),
    ("vstmia r0,{s0,s1}", 0xECC00A00),
    ("vld1.32 {d0},[r0]", 0xF420070F),
    ("vmov s0,s0",        0xEEB00A40),
]
for name, word in SAMPLES:
    uc.mem_write(BASE, (0xEAFFFFFE).to_bytes(4, "little"))      # 自旋
    uc.mem_write(BASE+4, word.to_bytes(4, "little"))
    uc.mem_write(BASE+8, (0xEAFFFFFE).to_bytes(4, "little"))
    ins = list(md.disasm(word.to_bytes(4,"little"), BASE+4))
    got = ins[0].mnemonic + " " + ins[0].op_str if ins else "?"
    uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
    uc.reg_write(UC_ARM_REG_PC, BASE+4)
    try:
        uc.emu_start(BASE+4, 0, count=1)
        print("  %-22s (0x%08X) capstone:%s  -> 执行成功" % (name, word, got))
    except unicorn.UcError as e:
        print("  %-22s (0x%08X) capstone:%s  -> **失败**: %s" % (name, word, got, str(e)[:50]))
print()
# CPACR
try:
    code = bytes.fromhex("110F11EE1EFF2FE1")  # mrc p15,0,r0,c1,c0,2 ; bx lr
    uc.mem_write(BASE+0x100, code)
    uc.mem_write(BASE+0x104, (0xEAFFFFFE).to_bytes(4,"little"))
    uc.reg_write(UC_ARM_REG_PC, BASE+0x100)
    uc.emu_start(BASE+0x100, 0, count=2)
    print("  CPACR(cp15 c1 c0 2) = 0x%08X" % uc.reg_read(unicorn.arm_const.UC_ARM_REG_R0))
except unicorn.UcError as e:
    print("  读 CPACR 失败: %s" % str(e)[:60])
