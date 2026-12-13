# -*- coding: utf-8 -*-
"""M26v：粗定位翻转条数 + 判定触发者是不是"那次 guest 拷贝"。"""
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
CPSR, SP, LR = 0x20000010, 0x40032E7C, 0x0203E1BC
LOW_SRC, LOW_LEN = 0x020D541C, 0x3DC0

host0 = Cpu(img); host0.timer_enable = False
got = {"v": None}
def onw(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host0.mu.hook_add(UC_HOOK_MEM_WRITE, onw)
host0.run(entry=RESET, max_ins=700_000); host0.mu.hook_del(hh)

def make_run(stop_ins):
    host = Cpu(img); host.timer_enable = False
    sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
    uc = sc.uc
    st = {"n": 0, "spin": 0, "del": False}
    def onc(u, address, size, user):
        st["n"] += 1
        if address == SPIN_LD:
            st["spin"] += 1
            if not st["del"] and st["spin"] >= 2:
                u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
    h = uc.hook_add(UC_HOOK_CODE, onc)
    sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
    while st["n"] < stop_ins:
        r = sc.run(max_ins=min(4_000, stop_ins - st["n"]), timeout_s=60.0)
        if r["reason"] != "count" or r["guard"]: break
    uc.hook_del(h)
    return sc, st["n"]

def probe(sc):
    uc = sc.uc
    uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0); uc.reg_write(UC_ARM_REG_SP, SP)
    seen = []
    hp = uc.hook_add(UC_HOOK_CODE, lambda u, a, s, x: (seen.append(a), u.emu_stop() if len(seen) >= 2 else None))
    try:
        uc.emu_start(0x3C, 0, timeout=500_000, count=2); err = ""
    except Exception as exc:
        err = " ERR=%r" % (exc,)
    uc.hook_del(hp)
    return [hex(a) for a in seen], uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF, err

print("=== 粗定位（每点新建实例跑到 N 条，再执行 0x3C 两条）===")
last = None
for n in (8_000, 12_000, 15_000, 16_000, 17_000, 18_000, 20_000, 22_000, 26_000, 30_000):
    sc, real = make_run(n)
    seen, pc, err = probe(sc)
    ok = ("0x3c" in seen)
    print("  N=%-6d(实到 %-6d) 0x3C 可执行=%-5s 执行=%r PC=0x%08X%s"
          % (n, real, ok, seen, pc, err))
    last = (n, ok)

print("\n=== 判定：跑到 12,000 条（拷贝之前）手工 API 写低端块，再执行 0x3C ===")
sc, real = make_run(12_000)
sc.uc.mem_write(0x0, img[LOW_SRC - BASE: LOW_SRC - BASE + LOW_LEN])
sc.uc.ctl_flush_tb()
seen, pc, err = probe(sc)
print("  API 写块后：执行=%r PC=0x%08X%s" % (seen, pc, err))

print("\n=== 对照：跑到 12,000 条，不改内存，直接执行 0x3C ===")
sc, real = make_run(12_000)
seen, pc, err = probe(sc)
print("  原样：执行=%r PC=0x%08X%s" % (seen, pc, err))
