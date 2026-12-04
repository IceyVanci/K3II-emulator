
# -*- coding: utf-8 -*-
"""B-1 + A-1 同时开工：
A-1: IRQ 表 +4 字段（0x022F323C / 0x022F33BC / 0x022F33DC）到底是什么
B-1: C-Core 的 7 个异常向量
"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from capstone import *
from k3ii.engine.cpu import Cpu

IMG = open("_analysis/p0_image.bin", "rb").read()
B = 0x02000000
def u32(a):
    o = a - B
    return int.from_bytes(IMG[o:o+4], "little") if 0 <= o < len(IMG)-4 else None
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

print("=" * 62)
print("A-1：IRQ 表 +4 字段的指向（0x022F323C / 0x022F33BC / 0x022F33DC）")
print("=" * 62)
for t in (0x022F321C, 0x022F323C, 0x022F33BC, 0x022F33DC):
    print("--- 0x%08X ---" % t)
    n = 0
    for i in md.disasm(bytes(IMG[t-B:t-B+0x40]), t):
        lit = ""
        if "[pc," in i.op_str:
            try:
                dd = int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"), 16)
                va = i.address + 8 + (dd if dd < 0x800 else dd - 0x1000)
                lit = "   ; [0x%08X]=0x%08X" % (va, u32(va))
            except Exception: pass
        print("   0x%08X  %-8s %s%s" % (i.address, i.mnemonic, i.op_str, lit)); n += 1
        if n >= 8: break
    print()

# 这些地址在表里是「每项 +4」，看看表项 +0 与 +8 是否真的为 0
print("IRQ 表 0xB0 项完整 dump（0x409F5408 起 0x40 字节）:")
a9 = Cpu(IMG, mode="strict", with_devices=True)
a9.timer_enable = True
a9.run(max_ins=3_600_000)
for off in range(0, 0x40, 4):
    a = 0x409F5408 + off
    print("   +0x%02X = 0x%08X" % (off, int.from_bytes(bytes(a9.mu.mem_read(a,4)),"little")))

print()
print("=" * 62)
print("B-1：C-Core 的异常向量（ITCM 0x00000000）")
print("=" * 62)
uc = a9.mu
cc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
for bb, ss in [(0x00000000,0x00100000),(0x00100000,0x00100000),(0x02000000,0x01000000),
               (0x01000000,0x00100000),(0xC0000000,0x00010000),(0x40000000,0x00100000)]:
    try: data = bytes(uc.mem_read(bb, ss))
    except Exception: data = None
    try: cc.mem_map(bb, ss)
    except Exception: pass
    if data: cc.mem_write(bb, data)
SK = collections.Counter()
def on_inv(u, user):
    pc = u.reg_read(UC_ARM_REG_PC)
    try: SK[int.from_bytes(bytes(cc.mem_read(pc,4)),"little")] += 1
    except Exception: pass
    u.reg_write(UC_ARM_REG_PC, pc + 4); return True
cc.hook_add(unicorn.UC_HOOK_INSN_INVALID, on_inv)
SVC = collections.Counter()
def on_intr(u, intno, user):
    pc = u.reg_read(UC_ARM_REG_PC)
    SVC[(pc, u.reg_read(UC_ARM_REG_R7))] += 1
    u.reg_write(UC_ARM_REG_PC, pc + 4); return True
cc.hook_add(unicorn.UC_HOOK_INTR, on_intr)
cc.reg_write(UC_ARM_REG_SP, 0xC0008000)
cc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0x40)
for rnd in range(40):
    try:
        cc.emu_start(0x02020100 if rnd == 0 else cc.reg_read(UC_ARM_REG_PC), 0, count=200_000)
        break
    except unicorn.UcError as e:
        if "UNMAPPED" in str(e):
            p = cc.reg_read(UC_ARM_REG_PC)
            try: w = int.from_bytes(bytes(cc.mem_read(p,4)),"little")
            except Exception: w = 0
            rn=(w>>16)&0xF; off=w&0xFFF; up=(w>>23)&1
            M={0:UC_ARM_REG_R0,1:UC_ARM_REG_R1,2:UC_ARM_REG_R2,3:UC_ARM_REG_R3,4:UC_ARM_REG_R4,
               5:UC_ARM_REG_R5,6:UC_ARM_REG_R6,7:UC_ARM_REG_R7,13:UC_ARM_REG_SP,14:UC_ARM_REG_LR}
            ad = cc.reg_read(M.get(rn,UC_ARM_REG_R0)) + (off if up else -off)
            try: cc.mem_map(ad & ~0xFFF, 0x1000)
            except Exception: pass
        else: break
names = ["Reset", "Undef", "SVC", "PrefetchAbort", "DataAbort", "IRQ", "FIQ", "(resrv)"]
print("  ITCM 0x00000000 起 8 个字 = C-Core 的异常向量表:")
for i in range(8):
    v = int.from_bytes(bytes(cc.mem_read(i*4,4)),"little")
    print("    0x%02X %-14s 0x%08X" % (i*4, names[i], v))
print()
print("  SVC 现场 (pc, r7) 前 6:", [("pc=0x%08X r7=0x%X x%d" % (p,r,n)) for (p,r),n in SVC.most_common(6)])
print("  ITCM 中被写入的非零页数:", sum(1 for i in range(0,0x100000,0x400)
                                   if any(bytes(cc.mem_read(i,0x400)))))
