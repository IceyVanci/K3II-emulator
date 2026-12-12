# -*- coding: utf-8 -*-
"""P0 续：第二核的 init 表拷贝**到底跑了没有**？（对目的区间挂钩）"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2

IMG = os.path.join(HERE, "p0_image.bin"); BASE = 0x02000000
RESET, HANDOFF, SPIN = 0x02000200, 0xC0001FFC, 0x02000424
REGIONS = {
    "low ITCM 0x00000000 (向量表)": (0x00000000, 0x00004000),
    "ITCM 0x00102800": (0x00102800, 0x00102800 + 0x894),
    "ITCM 0x00103094": (0x00103094, 0x00103094 + 0xF4),
    "ITCM 0x00103188": (0x00103188, 0x00103188 + 0x978),
    "SRAM 0x01000000": (0x01000000, 0x01100000),
    "DRAM 0x40004000": (0x40004000, 0x40007000),
}
INIT_LOOP = {0x020214FC: "C 启动入口", 0x02021524: "表项循环头", 0x02021540: "拷贝环(memcpy16)",
             0x02021568: "另一拷贝函数", 0x020B4CD0: "开 MMU"}

def main():
    img = open(IMG, "rb").read()
    host = Cpu(img); host.timer_enable = False
    got = {"v": None}
    def on_hw(u, a, address, size, value, user):
        if address <= HANDOFF < address + size and value:
            got["v"] = value & 0xFFFFFFFF
    host.mu.hook_add(UC_HOOK_MEM_WRITE, on_hw)
    host.run(entry=RESET, max_ins=700_000)

    sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
    uc = sc.uc
    st = {"n": 0, "spin": 0, "del": False, "writes": {k: 0 for k in REGIONS},
          "first_pc": {}, "init": {k: 0 for k in INIT_LOOP}, "last": None}
    def on_code(u, address, size, user):
        st["n"] += 1
        st["last"] = address
        if address == SPIN:
            st["spin"] += 1
            if not st["del"] and st["spin"] >= 2:
                u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
        if address in st["init"]:
            st["init"][address] += 1
    def mk(name):
        def cb(u, access, address, size, value, user):
            st["writes"][name] += 1
            if name not in st["first_pc"]:
                st["first_pc"][name] = (st["n"], u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF, address)
        return cb
    uc.hook_add(UC_HOOK_CODE, on_code)
    for name, (lo, hi) in REGIONS.items():
        uc.hook_add(UC_HOOK_MEM_WRITE, mk(name), begin=lo, end=hi - 1)
    sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
    t0 = time.perf_counter()
    while st["n"] < 1_200_000:
        r = sc.run(max_ins=100_000, timeout_s=60.0)
        if r["reason"] != "count" or r["guard"]:
            break
    print("真实 %d 条，%.1f s，停因 %r guard=%r 末 pc=0x%08X"
          % (st["n"], time.perf_counter() - t0, r["reason"], r["guard"], r["pc"]))
    print("\ninit 相关 PC 命中：")
    for a, name in INIT_LOOP.items():
        print("   0x%08X %-16s %d 次" % (a, name, st["init"][a]))
    print("\n目的区间写次数：")
    for name in REGIONS:
        print("   %-28s %6d 次 %s" % (name, st["writes"][name],
              ("首写 ins=%d pc=0x%08X addr=0x%08X" % st["first_pc"][name]) if name in st["first_pc"] else ""))

main()
