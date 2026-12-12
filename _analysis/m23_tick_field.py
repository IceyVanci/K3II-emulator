# -*- coding: utf-8 -*-
"""R03：找固件自己的 tick 计数字段（RAM 里每来一次 IRQ29 就 +1 的字）。

做法：开定时器跑一段 -> 快照 DRAM -> 再跑一段（多 N 个 tick）-> 快照 -> 比对
      只保留「增加量在 [1, 2N] 之间」且**单调**的 32 位字。
用法：py _analysis/m23_tick_field.py
"""
import os, struct, sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)

import profiles
from unicorn.arm_const import UC_ARM_REG_PC

DRAM = (0x40000000, 0x40C00000)

def snap(cpu):
    return bytes(cpu.mu.mem_read(DRAM[0], DRAM[1] - DRAM[0]))

def main():
    cpu, prof = profiles.build("P-cold")
    cpu.timer_enable = True
    cpu.timer_irq = 29
    print("timer_period =", cpu.timer_period() if hasattr(cpu, "timer_period") else "?")
    # 第一段：跑过启动 + 若干 tick
    cpu.run(entry=profiles.RESET_ENTRY, max_ins=1_600_000)
    t1, i1 = cpu.timer_ticks, cpu.ins
    a = snap(cpu)
    # 第二段：再跑 800,000 条
    cpu.run(entry=cpu.mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 800_000)
    t2, i2 = cpu.timer_ticks, cpu.ins
    b = snap(cpu)
    print("段1: ins=%d ticks=%d | 段2: ins=%d ticks=%d | 本段新增 tick=%d"
          % (i1, t1, i2, t2, t2 - t1))
    n = t2 - t1
    if n <= 0:
        print("没有 tick 发生，判据不成立")
        return
    cands = []
    for off in range(0, len(a) - 3, 4):
        va, vb = struct.unpack_from("<I", a, off)[0], struct.unpack_from("<I", b, off)[0]
        d = (vb - va) & 0xFFFFFFFF
        if 1 <= d <= 2 * n:
            cands.append((DRAM[0] + off, va, vb, d))
    print("候选字 %d 个（增加量 1..%d）" % (len(cands), 2 * n))
    # 优先看「增加量 == n」的
    exact = [c for c in cands if c[3] == n]
    print("增加量正好等于 %d 的：%d 个" % (n, len(exact)))
    for addr, va, vb, d in exact[:20]:
        print("   0x%08X  %d -> %d  (+%d)" % (addr, va, vb, d))
    print("其它候选（前 20）：")
    for addr, va, vb, d in [c for c in cands if c[3] != n][:20]:
        print("   0x%08X  %d -> %d  (+%d)" % (addr, va, vb, d))

main()
