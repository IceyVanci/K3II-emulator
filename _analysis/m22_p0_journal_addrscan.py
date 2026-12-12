# -*- coding: utf-8 -*-
"""L1 可行性探针（v14.0 / P0-a）：设备写历史里有没有「代码地址样」的值。

背景：第二核停止在 pc=0x3C（PrefetchAbort），缺「第二核启动地址」真机参照。
若固件自己会往某个设备寄存器写「第二核启动地址」，则 Router.log 里必然出现
落在代码段的 32 位值。零猜测取证：只看固件自己写下的值。

数据源：k3ii.bus.router.Router.log —— 已存在，容量 4,096 条，P-cold 的 1,247 条写全在内。
判据：命中 -> 列出 (ins?, pc, 设备@偏移, 值)；未命中 -> 明确负结论。
用法：py _analysis/m22_p0_journal_addrscan.py
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

import profiles

CODE = ((0x00100000, 0x00300000), (0x01000000, 0x01100000),
        (0x02000000, 0x0300F000), (0xC0000000, 0xC0010000))


def looks_code(v):
    if v == 0 or v == 0xFFFFFFFF or v % 2:
        return False
    return any(lo <= v < hi for lo, hi in CODE)


def main():
    cpu, prof = profiles.build("P-cold")
    from unicorn.arm_const import UC_ARM_REG_PC
    target = cpu.ins + int(prof["ins"])
    entry = profiles.RESET_ENTRY
    guard = 0
    while cpu.ins < target:
        guard += 1
        if guard > 64:
            break
        cpu._stop_reason = ""
        cpu.run(entry=entry, max_ins=target)
        entry = cpu.mu.reg_read(UC_ARM_REG_PC)
        if cpu._stop_reason in ("uc-error", "strict-unknown-access",
                                "strict-noexec", "max-instructions", "guard"):
            break
        if cpu._stop_reason == "idle-wfi":
            break
    log = cpu.router.log
    print("设备写 %d 次（Router.writes=%d）；log 记录 %d 条；停在 %d 条 / %s"
          % (len(log), cpu.router.writes, len(log), cpu.ins, cpu._stop_reason))
    hits = [t for t in log if looks_code(t[2])]
    print("== 代码地址样值命中 %d 条 ==" % len(hits))
    for pc, addr, val, size in hits[:40]:
        dev = cpu.router.find(addr)
        name = dev.name if dev is not None else "?"
        off = addr - dev.base if dev is not None else -1
        print("  pc=0x%08X %-14s +0x%03X <- 0x%08X (size=%d)"
              % (pc or 0, name, off, val, size))
    # 次严：低 4 位未清零但也落在代码段窗口附近（可能是 Thumb 位或地址+标志）
    near = [t for t in log if not looks_code(t[2]) and
            (0x01000000 <= (t[2] & 0xFFFF0000) <= 0x03010000 or
             0x00100000 <= (t[2] & 0xFFFF0000) <= 0x00300000)]
    print("== 次严（高 16 位落在代码段，低 16 位任意）%d 条 ==" % len(near))
    for pc, addr, val, size in near[:30]:
        dev = cpu.router.find(addr)
        name = dev.name if dev is not None else "?"
        off = addr - dev.base if dev is not None else -1
        print("  pc=0x%08X %-14s +0x%03X <- 0x%08X (size=%d)"
              % (pc or 0, name, off, val, size))
    # 按设备汇总写次数，便于人工看「有没有哪台设备被写了一个可疑值」
    from collections import Counter
    c = Counter()
    for pc, addr, val, size in log:
        dev = cpu.router.find(addr)
        c[dev.name if dev is not None else "?"] += 1
    print("== 按设备计写次数 ==")
    for name, n in c.most_common():
        print("  %-16s %d" % (name, n))


main()
