# -*- coding: utf-8 -*-
"""M27a：真凶初判 —— 第 16,480 条的 mcr p15,c1,c0,0（SCTLR）打开了 MMU。
   ① 全镜像扫 TTBR(c2,c0,0) 写；② 跳过这次 SCTLR 写，看第二核能跑多远。"""
import os, struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
IMGB = os.path.join(HERE, "p0_image.bin"); img = open(IMGB, "rb").read()
BASE = 0x02000000; RESET, HANDOFF, SPIN_LD = 0x02000200, 0xC0001FFC, 0x02000424
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
MARK = {0x020214FC: "C启动", 0x0100F3A8: "thunk", 0x3C: "low0x3C", 0x40: "low0x40",
        0x0100F564: "SRAM目标", 0x02027464: "0x02027464", 0x020B4D44: "**SCTLR写**"}

print("=== ① 全镜像扫 CP15 关键写（TTBR / SCTLR / DACR / 域访问）===")
hits = []
for off in range(0, len(img) - 4, 4):
    w = struct.unpack_from("<I", img, off)[0]
    if (w & 0x0F000000) != 0x0E000000:      # 不是 coprocessor 指令
        continue
    if ((w >> 8) & 0xF) != 0xF:             # 不是 cp15
        continue
    crn = (w >> 16) & 0xF
    crm = w & 0xF
    opc1 = (w >> 21) & 7
    opc2 = (w >> 5) & 7
    rt = (w >> 12) & 0xF
    is_mcr = (w >> 20) & 1
    if not is_mcr:
        continue
    if (crn, crm, opc1, opc2) in ((2, 0, 0, 0), (1, 0, 0, 0), (3, 0, 0, 0), (5, 0, 0, 0), (13, 0, 0, 0)):
        hits.append((BASE + off, w, crn, rt, opc1, opc2, crm))
for addr, w, crn, rt, opc1, opc2, crm in hits[:24]:
    name = {2: "TTBR", 1: "SCTLR", 3: "DACR", 5: "DFSR/IFSR", 13: "FCSE"}.get(crn, "?")
    print("   0x%08X %08X  mcr p15,%d,r%d,c%d,c%d,%d  %s" % (addr, w, opc1, rt, crn, crm, opc2, name))
print("   共 %d 处" % len(hits))

print("\n=== ② 0x020B4C9C..0x020B4D50 反汇编（开 MMU 的那段）===")
for a in range(0x020B4C9C, 0x020B4D50, 4):
    w = struct.unpack_from("<I", img, a - BASE)[0]
    txt = "??"
    for i in md.disasm(struct.pack("<I", w), a):
        txt = "%s %s" % (i.mnemonic, i.op_str); break
    print("   0x%08X  %08X  %s" % (a, w, txt))

host = Cpu(img); host.timer_enable = False
got = {"v": None}
def onw(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host.mu.hook_add(UC_HOOK_MEM_WRITE, onw)
host.run(entry=RESET, max_ins=700_000); host.mu.hook_del(hh)
print("\n交班字 = 0x%08X" % (got["v"] or 0))

def run(skip_sctlr, budget, tag):
    host2 = Cpu(img); host2.timer_enable = False
    sc = SC2.SecondCore(host2, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
    uc = sc.uc
    st = {"n": 0, "spin": 0, "del": False, "hit": {}, "ring": []}
    def onc(u, address, size, user):
        st["n"] += 1
        if address == SPIN_LD:
            st["spin"] += 1
            if not st["del"] and st["spin"] >= 2:
                u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
        if address == 0x020B4D44 and skip_sctlr:
            u.reg_write(UC_ARM_REG_PC, 0x020B4D48)   # 跳过 SCTLR 写
            return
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
    print("\n[%s] 条数=%d 停因=%r guard=%r" % (tag, st["n"], r["reason"], r["guard"]))
    print("   命中：%r" % ({MARK[k]: v for k, v in st["hit"].items()},))
    print("   末 10 条 PC：%r" % ([hex(a) for a in st["ring"]],))
    print("   SVC=%r 未知异常=%r skips=%d" % (dict(sc.svc), getattr(sc, "unknown_intr", None), sc.skips))
    return st

run(False, 600_000, "A 基线（不跳过 SCTLR）")
run(True, 2_000_000, "B 跳过 SCTLR 写（MMU 不开）")
