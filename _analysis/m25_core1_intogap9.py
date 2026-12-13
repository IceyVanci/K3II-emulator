# -*- coding: utf-8 -*-
"""M26i：判定「0x3C fetch abort」是不是 Unicorn 的 TB 失效问题（guest 写代码不刷 TB）。"""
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

def run_at(uc, entry, count=8):
    seen, ev = [], []
    def on_code(u, a, s, user):
        seen.append(a)
        if len(seen) >= count: u.emu_stop()
    def on_intr(u, intno, user):
        ev.append((intno, u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF)); u.emu_stop(); return True
    def on_unmapped(u, acc, address, size, value, user):
        ev.append(("unmapped", acc, hex(address))); return False
    hs = [uc.hook_add(UC_HOOK_CODE, on_code), uc.hook_add(UC_HOOK_INTR, on_intr),
          uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)]
    try:
        uc.emu_start(entry, 0, timeout=3_000_000, count=count); err = None
    except Exception as exc:
        err = repr(exc)
    for h in hs:
        try: uc.hook_del(h)
        except Exception: pass
    return seen, ev, err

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
cpsr = uc.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF
sp = uc.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF
lr = uc.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF
print("停在 thunk：第 %d 条 cpsr=0x%08X sp=0x%08X lr=0x%08X" % (st["n"], cpsr, sp, lr))

def attempt(label, prep=None):
    uc.reg_write(UC_ARM_REG_CPSR, cpsr); uc.reg_write(UC_ARM_REG_SP, sp); uc.reg_write(UC_ARM_REG_LR, lr)
    if prep: prep()
    seen, ev, err = run_at(uc, THUNK)
    print("  %-28s 执行=%r 事件=%r" % (label, [hex(a) for a in seen], ev))

attempt("① 直接跑（复现 abort）")
attempt("② ctl_flush_tb 之后", lambda: uc.ctl_flush_tb())
attempt("③ flush_tb + 重写 0x3C 4 字节", lambda: (uc.ctl_flush_tb(), uc.mem_write(0x3C, uc.mem_read(0x3C, 4))))
attempt("④ mem_protect 0..0x10000 = 7", lambda: (uc.mem_protect(0, 0x10000, 7), uc.ctl_flush_tb()))

# 反向：如果整块低端重写一遍（走 API 写 → 强制失效）是否就好了
def rewrite_low():
    uc.mem_write(0x00000000, bytes(uc.mem_read(0x00000000, 0x3DC0)))
    uc.ctl_flush_tb()
attempt("⑤ 整块低端 API 重写 + flush", rewrite_low)
