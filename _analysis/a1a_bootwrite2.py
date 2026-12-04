# -*- coding: utf-8 -*-
"""A-1a 第 9 步（动态）：只盯「分派表本体」与「表基址全局」，抓写者 PC。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import collections
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_CPSR
from k3ii.engine.cpu import Cpu

IMG = open("_analysis/p0_image.bin", "rb").read()
TBL_LO, TBL_HI = 0x409F0000, 0x40A30000

rec = {}


def on_write(uc_, access, address, size, value, user):
    if c._probing:
        return
    a = address
    if not (TBL_LO <= a < TBL_HI or a in (0x40308118, 0x4030832C, 0x404A7A8C)):
        return
    pc = uc_.reg_read(UC_ARM_REG_PC)
    k = (pc, a if a in (0x40308118, 0x4030832C, 0x404A7A8C) else (a & ~0x3F))
    e = rec.get(k)
    if e is None:
        rec[k] = [c.ins, value or 0, 1, c.ins, value or 0]
    else:
        e[2] += 1
        e[3] = c.ins
        e[4] = value or 0


c = Cpu(IMG, mode="strict")
uc = c.mu
uc.hook_add(UC_HOOK_MEM_WRITE, on_write)
out = c.run(max_ins=3600000)
print("基线自证: ins=%d stop=%s console=%s devwrite=%s"
      % (out["instructions"], out["stop_reason"], out.get("console_chars"), out.get("device_writes")))
print()
print("=== 命中的 (pc, 地址/0x40块) 共 %d 组 ===" % len(rec))
rows = sorted(rec.items(), key=lambda kv: kv[1][0])
tbl = [r for r in rows if TBL_LO <= r[0][1] < TBL_HI]
glb = [r for r in rows if r[0][1] in (0x40308118, 0x4030832C, 0x404A7A8C)]
print("  分派表本体命中 %d 组；全局命中 %d 组" % (len(tbl), len(glb)))
print()
print("--- 全局 0x40308118 / 0x4030832C / 0x404A7A8C 的全部写入 ---")
for (pc, a), e in glb:
    print("  [0x%08X] pc=0x%08X  ins=%-8d 首值=0x%08X 末值=0x%08X 次数=%d"
          % (a, pc, e[0], e[1], e[4], e[2]))
print()
print("--- 分派表本体：写入者汇总 ---")
bypc = collections.Counter()
for (pc, blk), e in tbl:
    bypc[pc] += e[2]
for pc, n in bypc.most_common(20):
    print("  pc=0x%08X  %d 次写入" % (pc, n))
print()
print("--- 分派表本体：前 40 条样本（按 ins 顺序）---")
for (pc, blk), e in tbl[:40]:
    print("  ins=%-8d pc=0x%08X 块=0x%08X 首值=0x%08X 次数=%d" % (e[0], pc, blk, e[1], e[2]))
print()
print("--- 分派表本体：块覆盖范围 ---")
blocks = sorted({blk for (pc, blk) in [k for k in rec]})
if blocks:
    print("  最小块=0x%08X 最大块=0x%08X 共 %d 个 0x40 块" % (blocks[0], blocks[-1], len(blocks)))
