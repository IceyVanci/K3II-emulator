# -*- coding: utf-8 -*-
"""X-24：A9 释放第二核的例程里，那两条「置 bit0」到底写了哪个地址？为什么会被跳过？"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
def rd(a):
    o = a - BASE
    return int.from_bytes(data[o:o+4], "little")
for a, imm in [(0x022EC3B4,0xBC),(0x022EC3B8,0xB4),(0x022EC3F8,0x80),(0x022EC408,0x74),
               (0x022EC3D0,0xA4)]:
    lit = a + 8 + imm
    print("  0x%08X ldr -> 池 0x%08X = 0x%08X" % (a, lit, rd(lit)))
print()
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print("== 0x022EC418 之后（失败分支）==")
off = 0x022EC418 - BASE
for ins in md.disasm(data[off:off+0x90], 0x022EC418):
    print("  0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
print()
print("== 动态：0x02753C3C 的返回值 + 0x022EC3A4 例程是否执行到尾 ==")
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R0
from k3ii.engine.cpu import Cpu
cpu = Cpu(data, mode="strict", with_devices=True)
cpu.timer_enable = True
rec = []
def hook(u, address, size, user):
    if address == 0x022EC3A4:
        rec.append(("进入释放例程", cpu.ins))
    elif address == 0x02753C3C:
        rec.append(("调 0x2753C3C", cpu.ins))
    elif address == 0x022EC3F0:
        rec.append(("比较返回值 r0=0x%X" % u.reg_read(UC_ARM_REG_R0), cpu.ins))
    elif address == 0x022EC3FC:
        rec.append(("读基址-1", cpu.ins))
    elif address == 0x022EC40C:
        rec.append(("读基址-2", cpu.ins))
h = cpu.mu.hook_add(UC_HOOK_CODE, hook, begin=0x02000000, end=0x03000000)
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=5_000_000)
cpu.mu.hook_del(h)
print("  跑了 %d 条" % cpu.ins)
for tag, ins in rec[:40]:
    print("    ins=%-10d %s" % (ins, tag))
