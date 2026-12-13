# -*- coding: utf-8 -*-
"""M27d：把 prefetch abort 按固件自己的向量投递（intno=3 -> 0x0C），看第二核能不能自己处理掉。"""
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
MARK = {0x020214FC: "C启动", 0x0100F3A8: "thunk", 0x3C: "low0x3C", 0x40: "low0x40",
        0x0100F564: "SRAM目标", 0x3770: "**pabt向量**", 0x0C: "**向量0x0C**", 0x3764: "svc目标"}

host = Cpu(img); host.timer_enable = False
got = {"v": None}
def onw(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host.mu.hook_add(UC_HOOK_MEM_WRITE, onw)
host.run(entry=RESET, max_ins=700_000); host.mu.hook_del(hh)

def run(exc_mode, budget, tag, patch_vec=None):
    saved = dict(SC2.EXC_TABLE)
    if patch_vec is not None:
        SC2.EXC_TABLE[3] = patch_vec
    host2 = Cpu(img); host2.timer_enable = False
    sc = SC2.SecondCore(host2, entry=RESET, sp=0xC0008000, svc_entry=exc_mode)
    uc = sc.uc
    st = {"n": 0, "spin": 0, "del": False, "hit": {}, "ring": [], "intr": {}}
    def onc(u, address, size, user):
        st["n"] += 1
        if address == SPIN_LD:
            st["spin"] += 1
            if not st["del"] and st["spin"] >= 2:
                u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
        if address in MARK and address not in st["hit"]:
            st["hit"][address] = st["n"]
        st["ring"].append(address)
        if len(st["ring"]) > 10: st["ring"].pop(0)
        if st["n"] >= budget: u.emu_stop()
    h = uc.hook_add(UC_HOOK_CODE, onc)
    sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
    while st["n"] < budget:
        r = sc.run(max_ins=min(100_000, budget - st["n"]), timeout_s=120.0)
        if r["reason"] != "count" or r["guard"]: break
    uc.hook_del(h)
    SC2.EXC_TABLE.clear(); SC2.EXC_TABLE.update(saved)
    print("\n[%s] 条数=%d 停因=%r guard=%r" % (tag, st["n"], r["reason"], r["guard"]))
    print("   命中：%r" % ({MARK[k]: v for k, v in st["hit"].items()},))
    print("   末 10 条 PC：%r" % ([hex(a) for a in st["ring"]],))
    print("   SVC=%r 未知异常=%r skips=%d" % (dict(sc.svc), getattr(sc, "unknown_intr", None), sc.skips))
    return st

run("lr_pc", 500_000, "A 基线（pabt 走兜底 pc+4）")
run("exc", 800_000, "B exc（按 EXC_TABLE 投递，pabt->0x3764）")
run("exc", 800_000, "C exc + pabt 投到固件向量 0x0C", patch_vec=("pabt", 0x17, 0x0C, 4))
