# -*- coding: utf-8 -*-
"""M27e：有界实验 —— 把 prefetch abort 按固件向量投递后，第二核能否自行恢复。"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_HOOK_INTR
from unicorn.arm_const import *
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
IMGB = os.path.join(HERE, "p0_image.bin"); img = open(IMGB, "rb").read()
BASE = 0x02000000; RESET, HANDOFF, SPIN_LD = 0x02000200, 0xC0001FFC, 0x02000424
MARK = {0x020214FC: "C启动", 0x0100F3A8: "thunk", 0x3C: "low3C", 0x40: "low40",
        0x0100F564: "SRAM目标", 0x3770: "pabt目标", 0x0C: "向量0x0C", 0x3764: "svc目标"}
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

host = Cpu(img); host.timer_enable = False
got = {"v": None}
def onw(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host.mu.hook_add(UC_HOOK_MEM_WRITE, onw)
host.run(entry=RESET, max_ins=700_000); host.mu.hook_del(hh)

def run(tag, patch=None, budget=300_000, max_intr=20_000):
    saved = dict(SC2.EXC_TABLE)
    if patch:
        SC2.EXC_TABLE.update(patch)
    host2 = Cpu(img); host2.timer_enable = False
    sc = SC2.SecondCore(host2, entry=RESET, sp=0xC0008000, svc_entry="exc")
    uc = sc.uc
    st = {"n": 0, "spin": 0, "del": False, "hit": {}, "intr": {}, "first": [], "ring": []}
    def onc(u, address, size, user):
        st["n"] += 1
        if address == SPIN_LD:
            st["spin"] += 1
            if not st["del"] and st["spin"] >= 2:
                u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
        if address in MARK and address not in st["hit"]:
            st["hit"][address] = st["n"]
        st["ring"].append(address)
        if len(st["ring"]) > 8: st["ring"].pop(0)
        if st["n"] >= budget:
            u.emu_stop()
    def oni(u, intno, user):
        st["intr"][intno] = st["intr"].get(intno, 0) + 1
        if len(st["first"]) < 8:
            st["first"].append((st["n"], intno, u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
                                u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF,
                                u.reg_read(UC_ARM_REG_CPSR) & 0x1F))
        if sum(st["intr"].values()) >= max_intr:
            u.emu_stop()
    h1 = uc.hook_add(UC_HOOK_CODE, onc)
    h2 = uc.hook_add(UC_HOOK_INTR, oni)
    sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
    while st["n"] < budget and sum(st["intr"].values()) < max_intr:
        r = sc.run(max_ins=min(20_000, budget - st["n"]), timeout_s=45.0)
        if r["reason"] not in ("count",) or r["guard"]:
            break
    for h in (h1, h2):
        try: uc.hook_del(h)
        except Exception: pass
    SC2.EXC_TABLE.clear(); SC2.EXC_TABLE.update(saved)
    pc = uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
    mode = uc.reg_read(UC_ARM_REG_CPSR) & 0x1F
    print("\n[%s]" % tag)
    print("   条数=%d 停因=%r guard=%r 末 PC=0x%08X mode=0x%02X" % (st["n"], r["reason"], r["guard"], pc, mode))
    print("   intno 计数=%r（2=SVC 3=pabt）" % (st["intr"],))
    print("   命中=%r" % ({MARK[k]: v for k, v in st["hit"].items()},))
    print("   前 8 次异常（条数, intno, PC, LR, mode）=%r" % (st["first"],))
    print("   末 8 条 PC=%r" % ([hex(a) for a in st["ring"]],))
    return st

run("A exc 默认 pabt->0x3764，跑到 460k", budget=460_000, max_intr=40_000)
run("B exc + pabt 投到固件向量 0x0C，跑到 460k", patch={3: ("pabt", 0x17, 0x0C, 4)}, budget=460_000, max_intr=40_000)
