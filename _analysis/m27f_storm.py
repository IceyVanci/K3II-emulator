# -*- coding: utf-8 -*-
"""M27f：418,334 之后的 prefetch abort 风暴 —— 前 12 次异常的现场。"""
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
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

host = Cpu(img); host.timer_enable = False
got = {"v": None}
def onw(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host.mu.hook_add(UC_HOOK_MEM_WRITE, onw)
host.run(entry=RESET, max_ins=700_000); host.mu.hook_del(hh)

host2 = Cpu(img); host2.timer_enable = False
sc = SC2.SecondCore(host2, entry=RESET, sp=0xC0008000, svc_entry="exc")
uc = sc.uc
def dis(a):
    try: b = bytes(uc.mem_read(a, 4))
    except Exception: return "??"
    for i in md.disasm(b, a):
        return "%s %s" % (i.mnemonic, i.op_str)
    return b.hex()
st = {"n": 0, "spin": 0, "del": False, "ev": [], "ring": [], "total3": 0}
def onc(u, address, size, user):
    st["n"] += 1
    if address == SPIN_LD:
        st["spin"] += 1
        if not st["del"] and st["spin"] >= 2:
            u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
    st["ring"].append(address)
    if len(st["ring"]) > 10: st["ring"].pop(0)
    if st["n"] >= 419_600: u.emu_stop()
def oni(u, intno, user):
    if intno == 3:
        st["total3"] += 1
        if st["n"] > 418_000 and len(st["ev"]) < 12:
            st["ev"].append((st["n"], u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
                             u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF,
                             u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF,
                             list(st["ring"])))
h1 = uc.hook_add(UC_HOOK_CODE, onc); h2 = uc.hook_add(UC_HOOK_INTR, oni)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
while st["n"] < 419_600:
    r = sc.run(max_ins=min(20_000, 419_600 - st["n"]), timeout_s=60.0)
    if r["reason"] != "count" or r["guard"]: break
uc.hook_del(h1); uc.hook_del(h2)
print("条数=%d 停因=%r pabt 总数=%d" % (st["n"], r["reason"], st["total3"]))
for n, pc, lr, cpsr, ring in st["ev"]:
    print("\n@pabt #%d  occ_pc=0x%08X LR=0x%08X CPSR=0x%08X mode=0x%02X" % (n, pc, lr, cpsr, cpsr & 0x1F))
    for a in ring[-6:]:
        print("     0x%08X  %s" % (a, dis(a)))
