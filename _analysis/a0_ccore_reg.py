
# -*- coding: utf-8 -*-
"""A-0：把 C-Core 跑到「硬件资源登记」这一步，直接从共享 DRAM 读出资源表。

【目标】资源 id 0x42 / 0xA0 / 0xA1 / 0x31..0x33 各自对应
        [resobj+0x10] = 数据寄存器地址, [resobj+0x24] = 掩码。
        拿到这两个量，模拟器就能在正确的地址造电平，0x0202C88C 会自动读出正确结果。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
import unicorn
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1,
                               UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin")
CK = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
a9, _ = S.restore(open(IMG, "rb").read(), S.read(CK), mode="strict", with_devices=True)
print("A9 恢复自 boot.k3s，ins=%d" % a9.ins)
rd = lambda a: int.from_bytes(bytes(a9.mu.mem_read(a, 4)), "little")
print("  0xC0001FFC = 0x%08X (释放标志)" % rd(0xC0001FFC))
print("  0xC0001FF8 = 0x%08X (C-Core 应答)" % rd(0xC0001FF8))
print("  A9 内存区: %s" % ", ".join("0x%08X-0x%08X" % (b, e) for b, e, p in a9.mu.mem_regions())[:400])
print()

uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
WANT = [(0x00000000, 0x00100000), (0x01000000, 0x01100000), (0x02000000, 0x03000000),
        (0x40000000, 0x40120000), (0xC0000000, 0xC0010000)]
copied = 0
for base, end in WANT:
    size = end - base
    data = None
    try:
        data = bytes(a9.mu.mem_read(base, size)); copied += 1
    except Exception:
        pass
    try:
        uc.mem_map(base, size)
    except Exception:
        pass
    if data is not None:
        try: uc.mem_write(base, data)
        except Exception: pass
print("搬入 %d/%d 个区" % (copied, len(WANT)))
print("  1MB SRAM 前 8 字节: %s" % bytes(uc.mem_read(0x01002400, 8)).hex(" "))

SKIP = collections.Counter()
def on_invalid(u, user):
    pc = u.reg_read(UC_ARM_REG_PC)
    try: SKIP[int.from_bytes(bytes(u.mem_read(pc, 4)), "little")] += 1
    except Exception: pass
    u.reg_write(UC_ARM_REG_PC, pc + 4)
    return True
uc.hook_add(unicorn.UC_HOOK_INSN_INVALID, on_invalid)

NEWP = []
def on_unmapped(u, access, address, size, value, user):
    page = address & ~0xFFF
    try:
        u.mem_map(page, 0x1000); NEWP.append(page)
    except Exception:
        pass
    return True
uc.hook_add(unicorn.UC_HOOK_MEM_UNMAPPED, on_unmapped)

WATCH = [0]
FIRST = [None]
def on_write(u, access, address, size, value, user):
    if 0x40006944 <= address < 0x40007830:
        WATCH[0] += 1
        if FIRST[0] is None:
            FIRST[0] = (u.reg_read(UC_ARM_REG_PC), address, value)
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, on_write, 1, 0, 0x40006944, 0x40007830)

uc.reg_write(UC_ARM_REG_SP, 0xC0008000)
uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0x40)
pc = 0x02020100
TOTAL = 0
for rnd in range(20):
    try:
        uc.emu_start(pc, 0, count=200_000)
        TOTAL += 200_000
        pc = uc.reg_read(UC_ARM_REG_PC)
        print("轮 %2d: 20 万条跑满, pc=0x%08X, 登记区写 %d 次" % (rnd, pc, WATCH[0]))
    except unicorn.UcError as e:
        pc = uc.reg_read(UC_ARM_REG_PC)
        print("轮 %2d: 停在 pc=0x%08X  %s" % (rnd, pc, str(e)[:80]))
        break
    if WATCH[0] > 300:
        print("   登记区已有写入，提前结束")
        break
print()
print("总指令 ~%d，自动映射新页 %d 个，跳过未实现指令 %d 次" % (TOTAL, len(NEWP), sum(SKIP.values())))
print("首次写登记区: %r" % (FIRST[0],))

REG = 0x40006944
print()
print("=== 登记表 0x%08X 前 8 槽原始内容 ===" % REG)
for i in range(8):
    a = REG + i*12
    print("  槽%-3d %08X: %s" % (i, a, "  ".join("%08X" % int.from_bytes(bytes(uc.mem_read(a+4*k,4)),"little") for k in range(3))))

print()
print("=== 逐 id 解析（slot+8 非 0 视为已登记） ===")
got = 0
for i in range(0x13D):
    a = REG + i*12
    try:
        w = [int.from_bytes(bytes(uc.mem_read(a+4*k, 4)), "little") for k in range(3)]
    except Exception:
        break
    if w[2]:
        got += 1
        if got <= 40:
            try:
                p10 = int.from_bytes(bytes(uc.mem_read(w[2]+0x10, 4)), "little")
                m24 = int.from_bytes(bytes(uc.mem_read(w[2]+0x24, 4)), "little")
                idb = int.from_bytes(bytes(uc.mem_read(w[2]+4, 4)), "little")
                lvl = None
                try: lvl = int.from_bytes(bytes(uc.mem_read(p10, 4)), "little")
                except Exception: pass
                print("  id 0x%03X slot=%08X..%08X obj=%08X(自报 id=0x%X) +0x10=%08X +0x24=%08X [addr]=%s"
                      % (i, w[0], w[1], w[2], idb, p10, m24, ("%08X" % lvl) if lvl is not None else "不可读"))
            except Exception as e:
                print("  id 0x%03X obj=%08X 解析失败 %r" % (i, w[2], e))
print("  共登记 %d 项" % got)
