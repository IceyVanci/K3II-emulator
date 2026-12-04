
# -*- coding: utf-8 -*-
"""为「第 4 条（A9 EXIU 按键）」与「第 1 条（C-Core SVC）」各拿一组落地所需的事实。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

IMG = open("_analysis/p0_image.bin", "rb").read()
def u32(buf, a):
    o = a - 0x02000000
    return int.from_bytes(buf[o:o+4], "little") if 0 <= o < len(buf)-4 else None

# ================= 第 4 条：A9 侧的 IRQ 与 EXIU =================
print("=" * 60)
print("第 4 条：A9 侧 IRQ 0xB0/0xBA/0xBB 是否有处理者")
print("=" * 60)
a9 = Cpu(IMG, mode="strict", with_devices=True)
a9.timer_enable = True
a9.run(max_ins=3_600_000)
uc = a9.mu
def mem32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)), "little")
    except Exception: return None
base = mem32(0x40308118)
print("IRQ 表基址 [0x40308118] = 0x%08X" % (base or 0))
if base:
    for irq in (0xAF, 0xB0, 0xBA, 0xBB, 0xBC):
        e = base + irq * 0x40
        print("  IRQ 0x%02X entry 0x%08X : +0=%s +4=%s +8=%s +0x10=%s" % (
            irq, e, mem32(e), mem32(e+4), mem32(e+8), mem32(e+0x10)))
print()
print("EXIU 设备（板级 0xFFF6F000）访问统计（严格基线 3.6M 内）:")
for d in a9.router.devices:
    if getattr(d, "name", "") == "exiu":
        print("   reads=%d writes=%d" % (sum(1 for k in a9.router.reads if 0xFFF6F000 <= k < 0xFFF70000),
                                          sum(1 for k in a9.router.writes if 0xFFF6F000 <= k < 0xFFF70000)))
        print("   影子内存前 16 字:", [hex(int.from_bytes(bytes(d.mem[i*4:i*4+4]),'little')) for i in range(8)])
print()
print("S1/S2/AF 的 IRQ 号：0xB0=176, 0xBA=186, 0xBB=187")
print("→ GIC 里对应的中断 ID 需要确认（本项目约定：GIC id = IRQ 表索引）")

# ================= 第 1 条：C-Core 的异常向量 =================
print()
print("=" * 60)
print("第 1 条：C-Core 的异常向量在哪（SVC 要跳到哪）")
print("=" * 60)
cc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
for b, s in [(0x00000000,0x00100000),(0x00100000,0x00100000),(0x02000000,0x01000000),
             (0x01000000,0x00100000),(0xC0000000,0x00010000),(0x40000000,0x00100000)]:
    try: data = bytes(uc.mem_read(b, s))
    except Exception: data = None
    try: cc.mem_map(b, s)
    except Exception: pass
    if data: cc.mem_write(b, data)
SKIP = collections.Counter()
def on_inv(uc_, user):
    pc = uc_.reg_read(UC_ARM_REG_PC)
    try: SKIP[int.from_bytes(bytes(cc.mem_read(pc,4)),"little")] += 1
    except Exception: pass
    uc_.reg_write(UC_ARM_REG_PC, pc + 4); return True
cc.hook_add(unicorn.UC_HOOK_INSN_INVALID, on_inv)
cc.reg_write(UC_ARM_REG_SP, 0xC0008000)
cc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0x40)
def run(pc, n):
    try:
        cc.emu_start(pc, 0, count=n); return "count 用尽"
    except unicorn.UcError as e:
        return str(e)
for rnd in range(40):
    msg = run(0x02020100 if rnd == 0 else cc.reg_read(UC_ARM_REG_PC), 200_000)
    if "count" in msg: break
    if "UNMAPPED" in msg:
        p = cc.reg_read(UC_ARM_REG_PC)
        try: w = int.from_bytes(bytes(cc.mem_read(p,4)),"little")
        except Exception: w = 0
        rn=(w>>16)&0xF; off=w&0xFFF; up=(w>>23)&1
        M={0:UC_ARM_REG_R0,1:UC_ARM_REG_R1,2:UC_ARM_REG_R2,3:UC_ARM_REG_R3,4:UC_ARM_REG_R4,
           5:UC_ARM_REG_R5,6:UC_ARM_REG_R6,7:UC_ARM_REG_R7,13:UC_ARM_REG_SP,14:UC_ARM_REG_LR}
        addr = cc.reg_read(M.get(rn,UC_ARM_REG_R0)) + (off if up else -off)
        try: cc.mem_map(addr & ~0xFFF, 0x1000)
        except Exception: pass
    else: break
print("C-Core 跑过之后，ITCM 里的异常向量（0x00000000 起 8 个字）:")
for i in range(8):
    print("   0x%08X: 0x%08X" % (i*4, int.from_bytes(bytes(cc.mem_read(i*4,4)),"little")))
print()
print("→ ARMv5 向量顺序: 0x00 Reset, 0x04 Undef, 0x08 SVC, 0x0C Prefetch, 0x10 Data, 0x14 IRQ, 0x18 FIQ")
