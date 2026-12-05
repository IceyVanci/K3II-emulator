# -*- coding: utf-8 -*-
"""M5-A1：-8 是谁写的？DPU 是否被读？(只记录，不改执行路径)"""
import os, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
import profiles

def main():
    cpu, prof = profiles.build("P-cold")
    mu = cpu.mu
    minus8_w = []
    obj_w = collections.Counter()      # (pc, off) 写 0x40A0_0000-0x40C0_0000
    dpu_r = collections.Counter()      # (pc, off)
    dpu_w = collections.Counter()
    b = 0x40A00000; e = 0x40C00000

    def hw(uc, access, address, size, value, user):
        if 0xFFFFFFF8 == (value & 0xFFFFFFFF):
            minus8_w.append((uc.reg_read(UC_ARM_REG_PC), address, cpu.ins, size))
        obj_w[(uc.reg_read(UC_ARM_REG_PC), address - 0x40BBD000)] += 1

    def hr(uc, access, address, size, value, user):
        dpu_r[(uc.reg_read(UC_ARM_REG_PC), address - 0x20800000)] += 1

    def hwd(uc, access, address, size, value, user):
        dpu_w[address - 0x20800000] += 1

    mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, hw, None, b, e - 1)
    mu.hook_add(unicorn.UC_HOOK_MEM_READ, hr, None, 0x20800000, 0x2082FFFF)
    mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, hwd, None, 0x20800000, 0x2082FFFF)

    st = cpu.run(entry=0x02000200, max_ins=4000000)
    print("ins=%d stop=%s" % (cpu.ins, st.get("stop_reason")))
    print("--- 写 -8 的现场 (%d 条) ---" % len(minus8_w))
    for pc, addr, ins, sz in minus8_w[:20]:
        print("   pc=%08X -> %08X size=%d ins=%d" % (pc, addr, sz, ins))
    print("--- 0x40A0_0000-0x40C0_0000 写次数=%d (不同 pc=%d) ---"
          % (sum(obj_w.values()), len(set(k[0] for k in obj_w))))
    for (pc, off), n in obj_w.most_common(8):
        print("   pc=%08X region+%08X n=%d" % (pc, off, n))
    print("--- DPU 读: 种类=%d 次数=%d ---" % (len(dpu_r), sum(dpu_r.values())))
    for (pc, off), n in dpu_r.most_common(12):
        print("   pc=%08X 0x2080%04X n=%d" % (pc, off & 0xFFFF, n))
    print("--- DPU 写: 种类=%d 次数=%d ---" % (len(dpu_w), sum(dpu_w.values())))
    for off, n in dpu_w.most_common(8):
        print("   0x2080%04X n=%d" % (off & 0xFFFF, n))
    # 结束时扫对象区里的 -8
    found = []
    for a in range(0x40BB0000, 0x40C00000, 4):
        try:
            v = int.from_bytes(bytes(mu.mem_read(a, 4)), "little")
        except Exception:
            continue
        if v == 0xFFFFFFF8:
            found.append(a)
    print("--- 结束态 0x40BB0000-0x40C00000 里值为 -8 的字 (%d) ---" % len(found))
    for a in found[:20]:
        print("   %08X" % a)

main()
