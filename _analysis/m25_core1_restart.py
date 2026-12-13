# -*- coding: utf-8 -*-
"""M26u：功能判定 —— 在真机状态里"换一个干净实例接着跑"，第二核能不能越过 418,334 那道坎。"""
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
THUNK = 0x0100F3A8
MILESTONES = {0x02020100: "主体", 0x0202025C: "设TCM", 0x02020FF8: "16KiB拷贝",
              0x020214FC: "C启动", 0x0100F3A8: "**thunk**", 0x3C: "**0x3C**",
              0x40: "**0x40**", 0x0100F564: "**SRAM目标**", 0x02027464: "**0x02027464**"}

host = Cpu(img); host.timer_enable = False
got = {"v": None}
def onw(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host.mu.hook_add(UC_HOOK_MEM_WRITE, onw)
host.run(entry=RESET, max_ins=700_000); host.mu.hook_del(hh)

def build():
    host2 = Cpu(img); host2.timer_enable = False
    host2.mu.mem_write(HANDOFF, got["v"].to_bytes(4, "little"))
    return SC2.SecondCore(host2, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")

def counter_hook(sc, budget, tag):
    uc = sc.uc
    st = {"n": 0, "hit": {}, "ring": []}
    def onc(u, address, size, user):
        st["n"] += 1
        if address in MILESTONES and address not in st["hit"]:
            st["hit"][address] = st["n"]
        st["ring"].append(address)
        if len(st["ring"]) > 10: st["ring"].pop(0)
        if st["n"] >= budget:
            u.emu_stop()
    h = uc.hook_add(UC_HOOK_CODE, onc)
    return st, h

# ---------- 阶段 1：原来那条路跑到 400,000（会在 418k 前停，所以跑 400k）----------
sc = build(); uc = sc.uc
st, h = counter_hook(sc, 400_000, "A")
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
while st["n"] < 400_000:
    r = sc.run(max_ins=min(50_000, 400_000 - st["n"]), timeout_s=120.0)
    if r["reason"] != "count" or r["guard"]: break
uc.hook_del(h)
print("阶段1：跑到 %d 条，命中里程碑 %r" % (st["n"], {hex(k): v for k, v in st["hit"].items()}))

regs = {name: uc.reg_read(getattr(unicorn.arm_const, "UC_ARM_REG_" + name)) & 0xFFFFFFFF
        for name in ("R0","R1","R2","R3","R4","R5","R6","R7","R8","R9","R10","R11","R12","SP","LR","CPSR","PC")}
regions = []
for b, e, p in uc.mem_regions():
    try:
        regions.append((b, e + 1 - b, bytes(uc.mem_read(b, e + 1 - b))))
    except Exception:
        pass
mem_mb = sum(len(d) for _, _, d in regions) / 1e6
print("  寄存器 PC=0x%08X CPSR=0x%08X；内存 %d 块 / %.1f MB" % (regs["PC"], regs["CPSR"], len(regions), mem_mb))

# ---------- 阶段 2A：原实例继续（对照，应该死在 thunk）----------
scA = sc; ucA = scA.uc
stA, hA = counter_hook(scA, 120_000, "A2")
while stA["n"] < 120_000:
    r = scA.run(max_ins=min(50_000, 120_000 - stA["n"]), timeout_s=120.0)
    if r["reason"] != "count" or r["guard"]: break
ucA.hook_del(hA)
print("\n阶段2A（原实例继续）：%d 条，命中 %r，末 PC=0x%08X"
      % (stA["n"], {hex(k): v for k, v in stA["hit"].items()},
         ucA.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF))

# ---------- 阶段 2B：新实例 + 搬内存 + 恢复寄存器，继续 ----------
scB = build(); ucB = scB.uc
for b, n, data in regions:
    try:
        ucB.mem_write(b, data)
    except Exception:
        pass
for name, v in regs.items():
    try:
        ucB.reg_write(getattr(unicorn.arm_const, "UC_ARM_REG_" + name), v)
    except Exception:
        pass
ucB.ctl_flush_tb()
scB.pc = regs["PC"]
stB, hB = counter_hook(scB, 2_000_000, "B")
while stB["n"] < 2_000_000:
    r = scB.run(max_ins=min(100_000, 2_000_000 - stB["n"]), timeout_s=120.0)
    if r["reason"] != "count" or r["guard"]: break
ucB.hook_del(hB)
print("\n阶段2B（新实例接续）：%d 条，停因=%r guard=%r" % (stB["n"], r["reason"], r["guard"]))
print("  命中：%r" % ({hex(k): v for k, v in stB["hit"].items()},))
print("  末 10 条 PC：%r" % ([hex(a) for a in stB["ring"]],))
print("  SVC=%r 未知异常=%r skips=%d"
      % (dict(scB.svc), getattr(scB, "unknown_intr", None), scB.skips))
