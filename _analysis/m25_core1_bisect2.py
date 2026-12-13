# -*- coding: utf-8 -*-
"""M26y：在 16,000..17,000 之间二分，找"低端页取指失效"的确切条数与现场。"""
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
CPSR, SP = 0x20000010, 0x40032E7C

host0 = Cpu(img); host0.timer_enable = False
got = {"v": None}
def onw(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host0.mu.hook_add(UC_HOOK_MEM_WRITE, onw)
host0.run(entry=RESET, max_ins=700_000); host0.mu.hook_del(hh)

def run_to(stop):
    host = Cpu(img); host.timer_enable = False
    sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
    uc = sc.uc
    st = {"n": 0, "spin": 0, "del": False, "ring": [], "loww": 0}
    def onc(u, address, size, user):
        st["n"] += 1
        if address == SPIN_LD:
            st["spin"] += 1
            if not st["del"] and st["spin"] >= 2:
                u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
        st["ring"].append(address)
        if len(st["ring"]) > 12: st["ring"].pop(0)
    def onw2(u, acc, address, size, value, user):
        if address < 0x10000: st["loww"] += 1
    hs = [uc.hook_add(UC_HOOK_CODE, onc), uc.hook_add(UC_HOOK_MEM_WRITE, onw2)]
    sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
    while st["n"] < stop:
        r = sc.run(max_ins=min(2_000, stop - st["n"]), timeout_s=60.0)
        if r["reason"] != "count" or r["guard"]: break
    for h in hs: uc.hook_del(h)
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

lo, hi = 16_000, 17_000    # lo 可用 / hi 不可用（已知）
while hi - lo > 8:
    mid = (lo + hi) // 2
    sc, st = run_to(mid)
    good = ok_at(sc)
    print("  N=%-6d 可执行=%-5s 低端写=%d" % (mid, good, st["loww"]))
    if good: lo = mid
    else: hi = mid

print("\n翻转区间：[%d, %d]" % (lo, hi))
sc, st = run_to(hi - 1)
print("  跑到 %d 条；最后 12 条 PC = %r" % (st["n"], [hex(a) for a in st["ring"]]))
print("  低端写次数 = %d" % st["loww"])
uc = sc.uc
print("  0x0..0x40 内容 = %s" % bytes(uc.mem_read(0, 0x40)).hex())
print("  0x3C 内容 = %s" % bytes(uc.mem_read(0x3C, 8)).hex())
