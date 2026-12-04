
# -*- coding: utf-8 -*-
"""C-Core 第三次：自动发现它需要哪些内存。

做法：跑 -> 撞到未映射访问 -> 把那一页按「未知外设」影子映射 -> 继续。
每一步都记录，最后输出「C-Core 访问了哪些区」。这不是建模，是探路。
"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_CPSR)
from k3ii.engine.cpu import Cpu

IMG = open("_analysis/p0_image.bin", "rb").read()
a9 = Cpu(IMG, mode="discovery", with_devices=True)
a9.timer_enable = True
a9.run(max_ins=800_000)
print("A9 已释放 C-Core: 0xC0001FFC = 0x%08X" % int.from_bytes(bytes(a9.mu.mem_read(0xC0001FFC,4)),"little"))

uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
REGIONS = [(0x02000000, 0x01000000), (0x01000000, 0x00100000),
           (0xC0000000, 0x00010000), (0x40000000, 0x00010000)]
for base, size in REGIONS:
    try: data = bytes(a9.mu.mem_read(base, size))
    except Exception: data = None
    try: uc.mem_map(base, size)
    except Exception: pass
    if data: uc.mem_write(base, data)

SKIP = collections.Counter()
def on_invalid(uc_, user):
    pc = uc_.reg_read(UC_ARM_REG_PC)
    try: SKIP[int.from_bytes(bytes(uc_.mem_read(pc,4)),"little")] += 1
    except Exception: pass
    uc_.reg_write(UC_ARM_REG_PC, pc + 4)
    return True
uc.hook_add(unicorn.UC_HOOK_INSN_INVALID, on_invalid)

MAPPED = []
def try_map(addr):
    page = addr & ~0xFFF
    if any(b <= page < b + s for b, s in MAPPED):
        return False
    try:
        uc.mem_map(page, 0x1000)
        MAPPED.append((page, 0x1000))
        return True
    except Exception:
        return False

uc.reg_write(UC_ARM_REG_SP, 0xC0008000)
uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0x40)
pc = 0x02020100
RUNS = 0
for rnd in range(60):
    try:
        uc.emu_start(pc, 0, count=200_000)
        print("轮 %d: count 用尽（正常跑满 20 万条），pc=0x%08X" % (rnd, uc.reg_read(UC_ARM_REG_PC)))
        RUNS += 1
        break
    except unicorn.UcError as e:
        p = uc.reg_read(UC_ARM_REG_PC)
        if "UNMAPPED" in str(e):
            # 从指令里取地址不可靠，改为读最近访问的地址：用 mem_read 试探不可行
            # 这里退化处理：记录 PC，并按 4 字节宽从寄存器推断
            addr = None
            for reg in ("R0","R1","R2","R3","R4","R5","R6","R7"):
                pass
            # 简单策略：逐个 reg 值尝试
            from unicorn.arm_const import (UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                                           UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,
                                           UC_ARM_REG_R7,UC_ARM_REG_LR)
            cands = [uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,
                                              UC_ARM_REG_R3,UC_ARM_REG_R4,UC_ARM_REG_R5,
                                              UC_ARM_REG_R6,UC_ARM_REG_R7,UC_ARM_REG_LR)]
            SNAP = bytes(uc.mem_read(p, 4)) if True else None
            w = int.from_bytes(bytes(uc.mem_read(p,4)), "little")
            # 解析 ldr/str 的立即数偏移与基址寄存器
            import re
            rn = (w >> 16) & 0xF
            off = w & 0xFFF
            base_val = uc.reg_read({0:UC_ARM_REG_R0,1:UC_ARM_REG_R1,2:UC_ARM_REG_R2,3:UC_ARM_REG_R3,
                                    4:UC_ARM_REG_R4,5:UC_ARM_REG_R5,6:UC_ARM_REG_R6,7:UC_ARM_REG_R7,
                                    13:UC_ARM_REG_SP,14:UC_ARM_REG_LR}.get(rn, UC_ARM_REG_R0))
            up = (w >> 23) & 1
            addr = base_val + off if up else base_val - off
            if try_map(addr):
                print("轮 %d: pc=0x%08X 指令 0x%08X 访问 0x%08X -> 已映射" % (rnd, p, w, addr))
            else:
                print("轮 %d: pc=0x%08X 指令 0x%08X 访问 0x%08X -> 映射失败/重复，停止" % (rnd, p, w, addr))
                break
        else:
            print("轮 %d: pc=0x%08X 停止 %s" % (rnd, p, e))
            break
print()
print("自动映射的区: %d 页" % len(MAPPED))
pages = sorted(set(p for p, _ in MAPPED))
for p in pages[:25]:
    print("   0x%08X" % p)
print()
print("跳过的未实现指令: %d 种 / %d 次" % (len(SKIP), sum(SKIP.values())))
for w, n in SKIP.most_common(6):
    print("   0x%08X x%d" % (w, n))
