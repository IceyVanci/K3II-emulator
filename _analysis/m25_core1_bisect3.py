# -*- coding: utf-8 -*-
"""M26z：翻转区间 [16476,16484] 内逐条定位 + 打印那几条指令。"""
import os, sys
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
CPSR, SP = 0x20000010, 0x40032E7C
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

host0 = Cpu(img); host0.timer_enable = False
got = {"v": None}
def onw(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host0.mu.hook_add(UC_HOOK_MEM_WRITE, onw)
host0.run(entry=RESET, max_ins=700_000); host0.mu.hook_del(hh)

def dis_at(uc, a):
    try: b = bytes(uc.mem_read(a, 4))
    except Exception: return "??"
    for i in md.disasm(b, a):
        return "%s %s" % (i.mnemonic, i.op_str)
    return b.hex()

def run_to(stop):
    host = Cpu(img); host.timer_enable = False
    sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
    uc = sc.uc
    st = {"n": 0, "spin": 0, "del": False, "ring": []}
    def onc(u, address, size, user):
        st["n"] += 1
        if address == SPIN_LD:
            st["spin"] += 1
            if not st["del"] and st["spin"] >= 2:
                u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
        st["ring"].append(address)
        if len(st["ring"]) > 16: st["ring"].pop(0)
    h = uc.hook_add(UC_HOOK_CODE, onc)
    sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
    while st["n"] < stop:
        r = sc.run(max_ins=min(2_000, stop - st["n"]), timeout_s=60.0)
        if r["reason"] != "count" or r["guard"]: break
    uc.hook_del(h)
    return sc, st

def ok_at(sc):
    uc = sc.uc
    uc.reg_write(UC_ARM_REG_CPSR, CPSR); uc.reg_write(UC_ARM_REG_SP, SP)
    seen = []
    hp = uc.hook_add(UC_HOOK_CODE, lambda u, a, s, x: (seen.append(a), u.emu_stop() if len(seen) >= 1 else None))
    try: uc.emu_start(0x3C, 0, timeout=300_000, count=1)
    except Exception: pass
    uc.hook_del(hp)
    return bool(seen)

for n in range(16_476, 16_486):
    sc, st = run_to(n)
    print("  N=%-6d ok=%-5s 末 PC=0x%08X (%s)" % (n, ok_at(sc), st["ring"][-1], dis_at(sc.uc, st["ring"][-1])))

sc, st = run_to(16_486)
print("\n最后 16 条 PC：")
for a in st["ring"]:
    print("   0x%08X  %s" % (a, dis_at(sc.uc, a)))
