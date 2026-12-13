# -*- coding: utf-8 -*-
"""M26m：把 abort 定位到具体页（真机状态里分别从 0x3C / 0x40 / 0x0100F564 起跑，并试 unmap/remap）。"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from unicorn import UC_HOOK_CODE, UC_HOOK_INTR, UC_HOOK_MEM_UNMAPPED, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
IMGB = os.path.join(HERE, "p0_image.bin"); img = open(IMGB, "rb").read()
BASE = 0x02000000; RESET, HANDOFF = 0x02000200, 0xC0001FFC
THUNK = 0x0100F3A8

def step(uc, entry, n=4):
    seen, ev = [], []
    hs = [uc.hook_add(UC_HOOK_CODE, lambda u, a, s, x: (seen.append(a), u.emu_stop() if len(seen) >= n else None)),
          uc.hook_add(UC_HOOK_INTR, lambda u, no, x: (ev.append((no, u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF)), u.emu_stop(), True)[2]),
          uc.hook_add(UC_HOOK_MEM_UNMAPPED, lambda u, acc, ad, sz, v, x: (ev.append(("unmapped", acc, ad, sz)), False)[1])]
    try:
        uc.emu_start(entry, 0, timeout=2_000_000, count=n)
    except Exception as exc:
        ev.append(("ERR", repr(exc)))
    for h in hs:
        try: uc.hook_del(h)
        except Exception: pass
    return [hex(a) for a in seen], ev

host = Cpu(img); host.timer_enable = False
got = {"v": None}
def onw(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host.mu.hook_add(UC_HOOK_MEM_WRITE, onw)
host.run(entry=RESET, max_ins=700_000); host.mu.hook_del(hh)
sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc"); uc = sc.uc
st = {"n": 0, "spin": 0, "del": False, "hit": False}
def onc(u, address, size, user):
    st["n"] += 1
    if address == 0x02000424:
        st["spin"] += 1
        if not st["del"] and st["spin"] >= 2:
            u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
    if address == THUNK and not st["hit"]:
        st["hit"] = True; u.emu_stop()
h = uc.hook_add(UC_HOOK_CODE, onc)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
while st["n"] < 1_300_000 and not st["hit"]:
    r = sc.run(max_ins=100_000, timeout_s=90.0)
    if r["reason"] != "count" or r["guard"]: break
uc.hook_del(h)
CPSR, SP, LR = 0x20000010, 0x40032E7C, 0x0203E1BC
def regs():
    uc.reg_write(UC_ARM_REG_CPSR, CPSR); uc.reg_write(UC_ARM_REG_SP, SP); uc.reg_write(UC_ARM_REG_LR, LR)
uc.ctl_flush_tb()

print("① 从 0x40 起（跳过 push）      ：", step(uc, 0x40, 3) if regs() is None else "")
regs(); print("② 从 0x0100F564 起（SRAM 目标）：", step(uc, 0x0100F564, 3))
regs(); print("③ 只跑 thunk 1 条再读 PC       ：", step(uc, THUNK, 1))

# 试 unmap/remap 低端第一页
low = bytes(uc.mem_read(0, 0x1000))
uc.mem_unmap(0, 0x1000)
uc.mem_map(0, 0x1000)
uc.mem_write(0, low)
uc.ctl_flush_tb(); regs()
print("④ unmap/remap 低端页后再走 thunk：", step(uc, THUNK, 5))

# 试 unmap/remap SRAM 0x0100F000 页
pg = 0x0100F000
srv = bytes(uc.mem_read(pg, 0x1000))
uc.mem_unmap(pg, 0x1000); uc.mem_map(pg, 0x1000); uc.mem_write(pg, srv)
uc.ctl_flush_tb(); regs()
print("⑤ unmap/remap SRAM 页后再走 thunk：", step(uc, THUNK, 5))

print("\n真机态关键量：CPSR=0x%08X SP=0x%08X LR=0x%08X" % (CPSR, SP, LR))
print("SP 所在页映射：", [(hex(b), hex(e)) for b, e, p in uc.mem_regions() if b <= 0x40032E6C <= e][:2])
print("0x3C=%s 0x40=%s 0x0100F564=%s"
      % (bytes(uc.mem_read(0x3C, 4)).hex(), bytes(uc.mem_read(0x40, 4)).hex(),
         bytes(uc.mem_read(0x0100F564, 4)).hex()))
