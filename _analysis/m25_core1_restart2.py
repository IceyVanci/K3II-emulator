# -*- coding: utf-8 -*-
"""M26u2：换干净实例接续（修正：交班字要在自旋第 2 圈投递）。"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
import unicorn
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
IMGB = os.path.join(HERE, "p0_image.bin"); img = open(IMGB, "rb").read()
BASE = 0x02000000; RESET, HANDOFF, SPIN_LD = 0x02000200, 0xC0001FFC, 0x02000424
MARK = {0x02020100: "主体", 0x0202025C: "设TCM", 0x02020FF8: "16KiB拷贝", 0x020214FC: "C启动",
        0x0100F3A8: "thunk", 0x3C: "low3C", 0x40: "low40", 0x0100F564: "SRAM目标",
        0x02027464: "0x02027464", 0x0203E1B4: "封装0x0203E1B4", 0x0203E1B8: "bl thunk"}

host = Cpu(img); host.timer_enable = False
got = {"v": None}
def onw(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host.mu.hook_add(UC_HOOK_MEM_WRITE, onw)
host.run(entry=RESET, max_ins=700_000); host.mu.hook_del(hh)
print("交班字 = 0x%08X" % (got["v"] or 0))

def build():
    host2 = Cpu(img); host2.timer_enable = False
    return SC2.SecondCore(host2, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")

def arm(sc, budget, deliver=True):
    uc = sc.uc
    st = {"n": 0, "spin": 0, "del": False, "hit": {}, "ring": []}
    def onc(u, address, size, user):
        st["n"] += 1
        if deliver and address == SPIN_LD:
            st["spin"] += 1
            if not st["del"] and st["spin"] >= 2:
                u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
        if address in MARK and address not in st["hit"]:
            st["hit"][address] = st["n"]
        st["ring"].append(address)
        if len(st["ring"]) > 8: st["ring"].pop(0)
        if st["n"] >= budget: u.emu_stop()
    return st, uc.hook_add(UC_HOOK_CODE, onc)

def drive(sc, st, budget, chunk=50_000):
    while st["n"] < budget:
        r = sc.run(max_ins=min(chunk, budget - st["n"]), timeout_s=120.0)
        if r["reason"] != "count" or r["guard"]:
            return r
    return {"reason": "count", "guard": None}

# -------- 阶段 1：跑到 thunk 之前（用 410,000 条预算，真机在 418,334 才到 thunk）--------
sc = build(); uc = sc.uc
st, h = arm(sc, 410_000)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
r = drive(sc, st, 410_000)
uc.hook_del(h)
print("阶段1：%d 条，命中 %r，PC=0x%08X"
      % (st["n"], {MARK[k]: v for k, v in st["hit"].items()}, uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF))

names = ("R0","R1","R2","R3","R4","R5","R6","R7","R8","R9","R10","R11","R12","SP","LR","CPSR","PC")
regs = {n: uc.reg_read(getattr(unicorn.arm_const, "UC_ARM_REG_" + n)) & 0xFFFFFFFF for n in names}
regions = []
for b, e, p in uc.mem_regions():
    try: regions.append((b, e + 1 - b, bytes(uc.mem_read(b, e + 1 - b))))
    except Exception: pass
print("  内存 %d 块 / %.1f MB" % (len(regions), sum(len(d) for _, _, d in regions) / 1e6))

# -------- 阶段 2A：原实例继续（对照）--------
stA, hA = arm(sc, st["n"] + 60_000, deliver=False)
rA = drive(sc, stA, st["n"] + 60_000)
uc.hook_del(hA)
print("\n2A 原实例：+%d 条，命中 %r，PC=0x%08X，停因=%r"
      % (stA["n"] - 410_000, {MARK[k]: (v - 410_000) for k, v in stA["hit"].items() if v > 410_000},
         uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF, rA["reason"]))

# -------- 阶段 2B：新实例接续 --------
scB = build(); ucB = scB.uc
for b, n, data in regions:
    try: ucB.mem_write(b, data)
    except Exception: pass
for nm, v in regs.items():
    try: ucB.reg_write(getattr(unicorn.arm_const, "UC_ARM_REG_" + nm), v)
    except Exception: pass
ucB.ctl_flush_tb(); scB.pc = regs["PC"]
BUD = 1_000_000
stB, hB = arm(scB, BUD, deliver=False)
rB = drive(scB, stB, BUD)
ucB.hook_del(hB)
print("\n2B 新实例：+%d 条，停因=%r guard=%r" % (stB["n"], rB["reason"], rB["guard"]))
print("  命中：%r" % ({MARK[k]: v for k, v in stB["hit"].items()},))
print("  末 8 条 PC：%r" % ([hex(a) for a in stB["ring"]],))
print("  SVC=%r 未知异常=%r skips=%d" % (dict(scB.svc), getattr(scB, "unknown_intr", None), scB.skips))
