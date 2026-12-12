# -*- coding: utf-8 -*-
"""L2 定案：启动全程里，服务表 0x40A09008 的每个槽到底被谁写过。

服务表 = 120 槽 × 56 字节，基址 0x40A09008（k3ii 之外的分析结论，2026-12-09 §31）。
本脚本在 P-cold 全程挂钩 UC_HOOK_MEM_WRITE 到 [0x40A09008, +120*56)，记录
(pc, addr, size, value)，按槽号聚合 —— 这是「谁登记了服务」的最后一份直接证据。

判定：
  * 若只有 4 个槽被写 -> 与动态 4 次注册一致，116 槽从未被任何代码碰过；
  * 若有桩填充代码批量写 -> 会看到同一个 pc 写多个槽（那是默认桩，不是真登记）。
用法：py _analysis/m22_l2_table_writes.py
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

import profiles
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC

TABLE = 0x40A09008
SLOTS = 120
STRIDE = 56
LO = TABLE
HI = TABLE + SLOTS * STRIDE


def main():
    cpu, prof = profiles.build("P-cold")
    uc = cpu.mu
    hits = []
    def on_write(uc, access, address, size, value, user):
        if LO <= address < HI:
            try:
                pc = uc.reg_read(UC_ARM_REG_PC)
            except Exception:
                pc = 0
            hits.append((pc, address, size, value))
    uc.hook_add(UC_HOOK_MEM_WRITE, on_write, begin=LO, end=HI - 1)

    target = cpu.ins + int(prof["ins"])
    entry = profiles.RESET_ENTRY
    guard = 0
    while cpu.ins < target:
        guard += 1
        if guard > 64:
            break
        cpu._stop_reason = ""
        cpu.run(entry=entry, max_ins=target)
        entry = uc.reg_read(UC_ARM_REG_PC)
        if cpu._stop_reason in ("uc-error", "strict-unknown-access",
                                "strict-noexec", "max-instructions", "guard"):
            break
        if cpu._stop_reason == "idle-wfi":
            break
    print("跑到 %d 条 / %s；表区间写事件 %d 次" % (cpu.ins, cpu._stop_reason, len(hits)))
    slots = {}
    for pc, addr, size, value in hits:
        idx = (addr - TABLE) // STRIDE
        slots.setdefault(idx, []).append((pc, addr, size, value))
    print("被写过的槽：%d / %d" % (len(slots), SLOTS))
    for idx in sorted(slots):
        rows = slots[idx]
        pcs = sorted({r[0] for r in rows})
        print("  槽 %-3d 写 %-3d 次  来自 pc %s" %
              (idx, len(rows), ", ".join("0x%08X" % p for p in pcs[:6]) +
               (" …" if len(pcs) > 6 else "")))
    from collections import Counter
    c = Counter(r[0] for r in hits)
    print("\n按 pc 聚合的写次数 top10：")
    for pc, n in c.most_common(10):
        print("  0x%08X  %d 次" % (pc, n))


main()
