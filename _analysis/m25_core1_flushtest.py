# -*- coding: utf-8 -*-
"""M26k：功能判定 —— 真机状态里那一跳到底是"固件错"还是"我们的 TB 缓存错"。

做法：跑到 thunk 前 2 万条时强制 uc.ctl_flush_tb() 一次，然后继续跑 200 万条，
      看它能不能正常走完 0x0100F3A8 -> 0x3C -> 0x0100F564 这条链，以及能跑到哪。
"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
IMGB = os.path.join(HERE, "p0_image.bin"); img = open(IMGB, "rb").read()
BASE = 0x02000000; RESET, HANDOFF, SPIN_LD = 0x02000200, 0xC0001FFC, 0x02000424
THUNK = 0x0100F3A8

def run(flush_at=None, budget=2_000_000, label=""):
    host = Cpu(img); host.timer_enable = False
    got = {"v": None}
    def onw(u, a, address, size, value, user):
        if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
    hh = host.mu.hook_add(UC_HOOK_MEM_WRITE, onw)
    host.run(entry=RESET, max_ins=700_000); host.mu.hook_del(hh)
    sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc"); uc = sc.uc
    st = {"n": 0, "spin": 0, "del": False, "flushed": False,
          "seen": set(), "low_run": 0, "tail": [], "in_gap": 0}
    def onc(u, address, size, user):
        st["n"] += 1
        if address == SPIN_LD:
            st["spin"] += 1
            if not st["del"] and st["spin"] >= 2:
                u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
        if address in (THUNK, 0x3C, 0x40, 0x0100F564):
            st["seen"].add(address)
        if address in (0x0100F3A8,) and address not in st["seen"]:
            pass
        if flush_at is not None and not st["flushed"] and st["n"] >= flush_at:
            st["flushed"] = True
            u.ctl_flush_tb()
        st["tail"].append(address)
        if len(st["tail"]) > 24: st["tail"].pop(0)
    h = uc.hook_add(UC_HOOK_CODE, onc)
    sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
    while st["n"] < budget:
        r = sc.run(max_ins=100_000, timeout_s=90.0)
        if r["reason"] != "count" or r["guard"]:
            break
        if not (st["n"] % 100_000) and False: pass
    uc.hook_del(h)
    print("[%s] flush_at=%r 条数=%d 停因=%r guard=%r PC=0x%08X"
          % (label, flush_at, st["n"], r["reason"], r["guard"],
             uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF))
    print("     命中 thunk/0x3C/0x40/0x0100F564 = %r"
          % (sorted(hex(a) for a in st["seen"]),))
    print("     末 12 条 PC = %r" % ([hex(a) for a in st["tail"][-12:]],))
    print("     SVC=%r 未知异常=%r skips=%d" % (dict(sc.svc), getattr(sc, "unknown_intr", None), sc.skips))
    return st

run(None, budget=600_000, label="基线（不 flush）")
run(400_000, budget=2_000_000, label="第 40 万条 flush 一次")
