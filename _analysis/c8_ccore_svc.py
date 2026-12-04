
# -*- coding: utf-8 -*-
"""C-Core 第四次：处理 SVC（它自己的内核调用），看启动能走多远。

ep_notes 说：0x020B529C = svc #9，写 0xA55A5AA5 到 0xC0001FF8 与 0x0100FFF8（Lebenszeichen/心跳），
之后是 GIC-Init 0x020B6140。我们正好停在 0x020B52A4——就在那附近。
"""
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
for base, size in [(0x02000000,0x01000000),(0x01000000,0x00100000),
                   (0xC0000000,0x00010000),(0x40000000,0x00010000)]:
    try: data = bytes(a9.mu.mem_read(base, size))
    except Exception: data = None
    try: uc.mem_map(base, size)
    except Exception: pass
    if data: uc.mem_write(base, data)
extra = set()
for page in (0x00000000,0x00001000,0x00002000,0x00003000,0x00102000,0x00103000,
             0x40010000,0x40011000,0x40108000,0x40109000,0x4010A000):
    try: uc.mem_map(page, 0x1000); extra.add(page)
    except Exception: pass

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
    try: w = int.from_bytes(bytes(uc_.mem_read(pc-4, 4)), "little")
    except Exception: w = 0
    SVC[(w & 0x00FFFFFF)] += 1
    SVC_PC[pc] += 1
    uc_.reg_write(UC_ARM_REG_R0, 0)
    uc_.reg_write(UC_ARM_REG_PC, pc + 4)
    return True
uc.hook_add(unicorn.UC_HOOK_INTR, on_intr)

uc.reg_write(UC_ARM_REG_SP, 0xC0008000)
uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0x40)
pc = 0x02020100
for rnd in range(80):
    try:
        uc.emu_start(pc, 0, count=300_000)
        print("轮 %d: 跑满 30 万条，pc=0x%08X" % (rnd, uc.reg_read(UC_ARM_REG_PC)))
        break
    except unicorn.UcError as e:
        p = uc.reg_read(UC_ARM_REG_PC)
        msg = str(e)
        if "UNMAPPED" in msg:
            try: w = int.from_bytes(bytes(uc_.mem_read if False else uc.mem_read(p,4)), "little")
            except Exception: w = 0
            rn = (w >> 16) & 0xF; off = w & 0xFFF; up = (w >> 23) & 1
            from unicorn.arm_const import (UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                                           UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,
                                           UC_ARM_REG_R7,UC_ARM_REG_LR)
            M = {0:UC_ARM_REG_R0,1:UC_ARM_REG_R1,2:UC_ARM_REG_R2,3:UC_ARM_REG_R3,4:UC_ARM_REG_R4,
                 5:UC_ARM_REG_R5,6:UC_ARM_REG_R6,7:UC_ARM_REG_R7,13:UC_ARM_REG_SP,14:UC_ARM_REG_LR}
            base_val = uc.reg_read(M.get(rn, UC_ARM_REG_R0))
            addr = base_val + off if up else base_val - off
            page = addr & ~0xFFF
            try:
                uc.mem_map(page, 0x1000); extra.add(page)
                print("轮 %d: pc=0x%08X 映射 0x%08X" % (rnd, p, page))
            except Exception:
                print("轮 %d: pc=0x%08X 访问 0x%08X 无法映射，停止" % (rnd, p, addr)); break
        else:
            print("轮 %d: pc=0x%08X 停止 %s" % (rnd, p, msg)); break
print()
print("SVC 次数: %d 次，种类 %d" % (sum(SVC.values()), len(SVC)))
for op, n in SVC.most_common(8):
    print("   svc 立即数 0x%X  x%d" % (op, n))
print("SVC 位置（前 8）:", [("0x%08X x%d" % (p,n)) for p,n in SVC_PC.most_common(8)])
print("跳过的未实现指令: %d 次" % sum(SKIP.values()))
print("心跳检查: 0xC0001FF8 = 0x%08X ; 0x0100FFF8 = 0x%08X ; 0x01002400 首字 = 0x%08X" % (
    int.from_bytes(bytes(uc.mem_read(0xC0001FF8,4)),"little"),
    int.from_bytes(bytes(uc.mem_read(0x0100FFF8,4)),"little"),
    int.from_bytes(bytes(uc.mem_read(0x01002400,4)),"little")))
