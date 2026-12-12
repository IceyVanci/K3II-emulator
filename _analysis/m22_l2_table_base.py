# -*- coding: utf-8 -*-
"""L2 定案（修正版）：服务表基址到底在哪 + 哪些槽是「真登记」。

上一版把窗口钉在文档里的 0x40A09008；本版把窗口放宽到 0x40A08000–0x40A0C000，
用「最小/最大写入地址」反推基址，并区分两种写：
  * 10 次/槽  = 0x02135348.. 的默认桩填充
  * 24 次/槽  = 0x02134C04.. 的真登记（14 个字 = 56 字节整槽）
用法：py _analysis/m22_l2_table_base.py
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

WIN_LO, WIN_HI = 0x40A08000, 0x40A0C000


def main():
    cpu, prof = profiles.build("P-cold")
    uc = cpu.mu
    hits = []
    def on_write(uc, access, address, size, value, user):
        if WIN_LO <= address < WIN_HI:
            try:
                pc = uc.reg_read(UC_ARM_REG_PC)
            except Exception:
                pc = 0
            hits.append((address, size, pc))
    uc.hook_add(UC_HOOK_MEM_WRITE, on_write, begin=WIN_LO, end=WIN_HI - 1)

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
    print("跑到 %d 条 / %s；窗口内写事件 %d 次" % (cpu.ins, cpu._stop_reason, len(hits)))
    if not hits:
        return
    lo = min(h[0] for h in hits)
    hi = max(h[0] for h in hits)
    print("写入地址范围：0x%08X … 0x%08X（%d 字节）" % (lo, hi, hi - lo + 4))
    # 用真实登记块推测基址：0x02134Cxx 系列写的起始地址
    real = sorted({h[0] for h in hits if 0x02134C00 <= h[2] <= 0x02134C40})
    print("\n真登记（pc=0x02134C0x）触及的地址 %d 个：" % len(real))
    for a in real[:8]:
        print("   0x%08X" % a)
    if real:
        print("   最小 = 0x%08X，最大 = 0x%08X" % (real[0], real[-1]))
        span = real[-1] - real[0]
        print("   跨度 %d 字节" % span)
        for stride in (56,):
            if span and span % stride == 0:
                print("   若 stride=%d：跨越 %d 个槽" % (stride, span // stride + 1))
        # 候选基址 = 最小真实登记地址 - k*56
        for k in range(0, 121):
            cand = real[0] - k * 56
            if cand == 0x40A08FD0 or cand == 0x40A09008:
                print("   候选基址 0x%08X （= 真登记最小地址 - %d*56）" % (cand, k))
    # 桩填充起点
    stub = sorted({h[0] for h in hits if 0x02135340 <= h[2] <= 0x02135370})
    if stub:
        print("\n桩填充（pc=0x0213534x）触及最小地址 0x%08X、最大 0x%08X、%d 个不同地址"
              % (stub[0], stub[-1], len(stub)))
        print("   若基址 = 0x%08X，则槽数 = %d" %
              (stub[0], (stub[-1] - stub[0]) // 56 + 1))
    # 每个「真登记」槽的完整写次数
    from collections import Counter
    per_addr = Counter(h[0] for h in hits)
    real_pcs = Counter(h[2] for h in hits if 0x02134C00 <= h[2] <= 0x02134C40)
    print("\n真登记 pc 分布：%s" % ", ".join("0x%08X×%d" % (p, n) for p, n in real_pcs.most_common(20)))


main()
