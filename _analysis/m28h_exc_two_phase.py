# -*- coding: utf-8 -*-
"""E47b：两段式探针 —— 先轻量跑到 418,300，再开详细日志看 exc 投递后的真实序列。"""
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
st = {"n": 0, "spin": 0, "del": False, "phase2": False, "ev": []}

def on_code_light(u, address, size, user):
    st["n"] += 1
    if address == SPIN_LD:
        st["spin"] += 1
        if not st["del"] and st["spin"] >= 2:
            u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
    if st["n"] >= 418_300 and not st["phase2"]:
        u.emu_stop()

h1 = uc.hook_add(UC_HOOK_CODE, on_code_light)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
while st["n"] < 418_300:
    r = sc.run(max_ins=min(20_000, 418_300 - st["n"]), timeout_s=60.0)
    if r["reason"] not in ("count",) or r["guard"]:
        break
uc.hook_del(h1)
print("阶段1：跑到 %d 条（停因 %r），交班=%s" % (st["n"], r["reason"], st["del"]))

# ---- 阶段2：详细日志 ----
st["phase2"] = True
def dis(a):
    try: b = bytes(uc.mem_read(a, 4))
    except Exception: return "??"
    for i in md.disasm(b, a):
        return "%s %s" % (i.mnemonic, i.op_str)
    return b.hex()
def on_code(u, address, size, user):
    st["n"] += 1
    if len(st["ev"]) < 80:
        st["ev"].append(("code", st["n"], address, u.reg_read(UC_ARM_REG_CPSR) & 0x1F,
                         u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF))
    else:
        u.emu_stop()
def on_intr(u, intno, user):
    if len(st["ev"]) < 80:
        st["ev"].append(("intr", st["n"], intno, u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
                         u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF))
    return None
h2 = uc.hook_add(UC_HOOK_CODE, on_code); h3 = uc.hook_add(UC_HOOK_INTR, on_intr)
budget = 420_000
while st["n"] < budget and len(st["ev"]) < 80:
    r = sc.run(max_ins=min(5_000, budget - st["n"]), timeout_s=60.0)
    if r["reason"] not in ("count",):
        break
uc.hook_del(h2); uc.hook_del(h3)
print("\n阶段2：%d 条，事件 %d 条" % (st["n"], len(st["ev"])))
for e in st["ev"][:70]:
    if e[0] == "code":
        print("  code n=%-7d 0x%08X mode=0x%02X LR=0x%08X  %s" % (e[1], e[2], e[3], e[4], dis(e[2])))
    else:
        print("  INTR n=%-7d intno=%d PC=0x%08X CPSR=0x%08X" % (e[1], e[2], e[3], e[4]))
