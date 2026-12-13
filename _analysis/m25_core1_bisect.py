# -*- coding: utf-8 -*-
"""M26o：二分「从第几条起，执行 0x3C 会 prefetch abort」。"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
IMGB = os.path.join(HERE, "p0_image.bin"); img = open(IMGB, "rb").read()
BASE = 0x02000000; RESET, HANDOFF = 0x02000200, 0xC0001FFC
CPSR, SP, LR = 0x20000010, 0x40032E7C, 0x0203E1BC

host0 = Cpu(img); host0.timer_enable = False
got = {"v": None}
def onw(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host0.mu.hook_add(UC_HOOK_MEM_WRITE, onw)
host0.run(entry=RESET, max_ins=700_000); host0.mu.hook_del(hh)
print("交班字 = 0x%08X" % got["v"])

def make(stop_ins):
    """跑到 stop_ins 条为止，返回 (sc, uc)。"""
    import copy
    host = Cpu(img); host.timer_enable = False
    host.mu.mem_write(HANDOFF, got["v"].to_bytes(4, "little"))
    # 直接把宿主内存拷进新实例会更慢；这里复用 Cpu 构造 + 手工补交班字
    sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
    st = {"n": 0, "spin": 0, "del": False}
    def onc(u, address, size, user):
        st["n"] += 1
        if address == 0x02000424:
            st["spin"] += 1
            if not st["del"] and st["spin"] >= 2:
                u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
    h = sc.uc.hook_add(UC_HOOK_CODE, onc)
    sc.reset(); sc.uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
    while st["n"] < stop_ins:
        n = min(20_000, stop_ins - st["n"])
        r = sc.run(max_ins=n, timeout_s=60.0)
        if r["reason"] != "count" or r["guard"]:
            break
    sc.uc.hook_del(h)
    return sc, st["n"]

def probe_3c(sc):
    uc = sc.uc
    uc.ctl_flush_tb()
    uc.reg_write(UC_ARM_REG_CPSR, CPSR); uc.reg_write(UC_ARM_REG_SP, SP); uc.reg_write(UC_ARM_REG_LR, LR)
    try:
        uc.emu_start(0x3C, 0, timeout=1_000_000, count=1)
        err = ""
    except Exception as exc:
        err = " ERR=%r" % (exc,)
    pc = uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
    return pc, err

for n in (10_000, 30_000, 60_000, 100_000, 200_000, 300_000, 400_000, 418_334):
    sc, real = make(n)
    pc, err = probe_3c(sc)
    ok = (pc == 0x40)
    print("  stop@%-7d 实到 %-7d 执行 0x3C -> PC=0x%08X  %s%s"
          % (n, real, pc, ("OK(跳到 0x40)" if ok else "**异常**"), err))
