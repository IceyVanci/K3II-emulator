# -*- coding: utf-8 -*-
"""A-1a 第 8 步（动态）：从复位起跑，用写钩子抓「谁初始化了分派表」。

只是加一个只读观察钩子，不改固件、不改模拟器语义。
"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu

IMG = open("_analysis/p0_image.bin", "rb").read()

# 关注区域
TBL_LO, TBL_HI = 0x409F2000, 0x40A20000      # 记录表本体
GLB_LO, GLB_HI = 0x40308000, 0x40309000      # 三个全局：0x40308118 / 0x4030832C / 0x404A7A8C
VECPTR = 0x404A7A8C

hits = []          # (ins, pc, addr, size, value)
c = Cpu(IMG, mode="strict")
uc = c.mu


def on_write(uc_, access, address, size, value, user):
    if c._probing:
        return
    a = address
    if TBL_LO <= a < TBL_HI or GLB_LO <= a < GLB_HI or a == VECPTR:
        if len(hits) < 4000:
            hits.append((c.ins, uc_.reg_read(UC_ARM_REG_PC), a, size, value or 0))


uc.hook_add(UC_HOOK_MEM_WRITE, on_write)
out = c.run(max_ins=3600000)
print("=== 严格基线自证（五项必须与基线一致） ===")
print("  instructions = %d   (基线 3539094)" % out["instructions"])
print("  stop_reason  = %s   (基线 idle-wfi)" % out["stop_reason"])
print("  console_chars= %s   (基线 6)" % out.get("console_chars"))
print("  device_writes= %s   (基线 1247)" % out.get("device_writes"))
print("  unmapped     = %s   (基线 0)" % out.get("unmapped"))
print()
print("=== 观察到的写入：%d 条 ===" % len(hits))
if hits:
    for ins, pc, addr, size, val in hits[:120]:
        print("  ins=%-9d pc=0x%08X  [0x%08X] <- 0x%08X (%d 字节)" % (ins, pc, addr, val, size))
    if len(hits) > 120:
        print("  ... 省略 %d 条" % (len(hits) - 120))
    import collections
    bypc = collections.Counter((pc, addr & 0xFFFFFFC0) for _, pc, addr, _, _ in hits)
    print()
    print("=== 按 (pc, 页内块) 汇总前 30 ===")
    for (pc, blk), n in bypc.most_common(30):
        print("  pc=0x%08X 块=0x%08X  %d 次" % (pc, blk, n))
else:
    print("  ** 3.6M 条以内没有任何对这三处的写入 **")
