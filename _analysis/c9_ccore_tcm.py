
# -*- coding: utf-8 -*-
"""C-Core 第五次：按 ep_notes 映射 ITCM(0x00000000) / DTCM(0x00100000)，一次给足。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *

IMG = open("_analysis/p0_image.bin", "rb").read()
from k3ii.engine.cpu import Cpu
a9 = Cpu(IMG, mode="discovery", with_devices=True)
a9.timer_enable = True
a9.run(max_ins=800_000)

uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
MAP = [
    (0x00000000, 0x00100000),   # ITCM 1 MiB
    (0x00100000, 0x00100000),   # DTCM 1 MiB
    (0x02000000, 0x01000000),   # ROM/XIP
    (0x01000000, 0x00100000),   # On-Chip SRAM（C-Core 搬代码到这里）
    (0xC0000000, 0x00010000),   # 共享 SRAM
    (0x40000000, 0x00100000),   # DRAM 前 1 MiB
]
for base, size in MAP:
    try: data = bytes(a9.mu.mem_read(base, size))
    except Exception: data = None
    try: uc.mem_map(base, size)
    except Exception: pass
    if data: uc.mem_write(base, data)

SKIP = collections.Counter(); SVC = collections.Counter(); SVC_PC = collections.Counter()
def on_invalid(uc_, user):
    pc = uc_.reg_read(UC_ARM_REG_PC)
    try: SKIP[int.from_bytes(bytes(uc_.mem_read(pc,4)),"little")] += 1
    except Exception: pass
    uc_.reg_write(UC_ARM_REG_PC, pc + 4)
    return True
uc.hook_add(unicorn.UC_HOOK_INSN_INVALID, on_invalid)

def on_intr(uc_, intno, user):
    pc = uc_.reg_read(UC_ARM_REG_PC)
    SVC_PC[pc] += 1
    uc_.reg_write(UC_ARM_REG_R0, 0)
    uc_.reg_write(UC_ARM_REG_PC, pc + 4)
    return True
uc.hook_add(unicorn.UC_HOOK_INTR, on_intr)

uc.reg_write(UC_ARM_REG_SP, 0xC0008000)
uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0x40)
pc = 0x02020100
mapped = set(b for b, _ in MAP)
stalls = 0
for rnd in range(120):
    try:
        uc.emu_start(pc, 0, count=300_000)
        print("轮 %d: 跑满 30 万条，pc=0x%08X" % (rnd, uc.reg_read(UC_ARM_REG_PC)))
        break
    except unicorn.UcError as e:
        p = uc.reg_read(UC_ARM_REG_PC)
        msg = str(e)
        if "UNMAPPED" in msg:
            try: w = int.from_bytes(bytes(uc.mem_read(p,4)), "little")
            except Exception: w = 0
            rn = (w >> 16) & 0xF; off = w & 0xFFF; up = (w >> 23) & 1
            M = {0:UC_ARM_REG_R0,1:UC_ARM_REG_R1,2:UC_ARM_REG_R2,3:UC_ARM_REG_R3,4:UC_ARM_REG_R4,
                 5:UC_ARM_REG_R5,6:UC_ARM_REG_R6,7:UC_ARM_REG_R7,13:UC_ARM_REG_SP,14:UC_ARM_REG_LR}
            base_val = uc.reg_read(M.get(rn, UC_ARM_REG_R0))
            addr = base_val + off if up else base_val - off
            page = addr & ~0xFFF
            if page in mapped:
                stalls += 1
                if stalls > 3:
                    print("轮 %d: pc=0x%08X 访问 0x%08X（页已映射）仍失败，停止" % (rnd, p, addr)); break
            else:
                try:
                    uc.mem_map(page, 0x1000); mapped.add(page)
                except Exception:
                    print("轮 %d: pc=0x%08X 访问 0x%08X 无法映射" % (rnd, p, addr)); break
        else:
            print("轮 %d: pc=0x%08X 停止 %s" % (rnd, p, msg)); break
print()
print("SVC 位置（前 6）:", [("0x%08X x%d" % (p,n)) for p,n in SVC_PC.most_common(6)])
print("未实现指令跳过: %d 次，种类 %d" % (sum(SKIP.values()), len(SKIP)))
print("自动补映射的页: %d" % len(mapped - set(b for b,_ in MAP)))
print()
print("关键检查:")
print("  0x01002400 首字 = 0x%08X  (若是 0xE3A00000 说明 C-Core 已把代码搬进 SRAM)" % int.from_bytes(bytes(uc.mem_read(0x01002400,4)),"little"))
print("  0x0100FFF8     = 0x%08X  (心跳)" % int.from_bytes(bytes(uc.mem_read(0x0100FFF8,4)),"little"))
print("  0xC0001FF8     = 0x%08X  (回执)" % int.from_bytes(bytes(uc.mem_read(0xC0001FF8,4)),"little"))
# SRAM 里搬进来的代码量
nz = 0
blk = bytes(uc.mem_read(0x01000000, 0x100000))
for i in range(0, len(blk), 0x100):
    if any(blk[i:i+0x100]): nz += 1
print("  SRAM 0x01000000 起非零页数（每页 0x100）: %d" % nz)
