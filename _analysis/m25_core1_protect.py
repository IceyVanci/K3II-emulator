# -*- coding: utf-8 -*-
"""M26l：真机状态里，对低端页做 mem_protect / API 重写 之后能不能执行 0x3C。"""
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
          uc.hook_add(UC_HOOK_MEM_UNMAPPED, lambda u, acc, ad, sz, v, x: (ev.append(("unmapped", acc, ad)), False)[1])]
    uc.emu_start(entry, 0, timeout=2_000_000, count=n)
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

regs = (0x20000010, 0x40032E7C, 0x0203E1BC)
def setregs():
    uc.reg_write(UC_ARM_REG_CPSR, regs[0]); uc.reg_write(UC_ARM_REG_SP, regs[1]); uc.reg_write(UC_ARM_REG_LR, regs[2])

setregs()
print("① 直接：", step(uc, THUNK, 5))
setregs(); uc.ctl_flush_tb()
print("② flush 后：", step(uc, THUNK, 5))
setregs(); uc.mem_protect(0, 0x10000, 7); uc.ctl_flush_tb()
print("③ mem_protect(0,64K,7)+flush：", step(uc, THUNK, 5))
setregs(); uc.mem_write(0x3C, bytes(uc.mem_read(0x3C, 4))); uc.mem_write(0x40, bytes(uc.mem_read(0x40, 4))); uc.ctl_flush_tb()
print("④ API 重写 0x3C/0x40 + flush：", step(uc, THUNK, 5))
# 换一个 4KB 页测试：把 0x1000..0x1010 处的指令也 API 重写，看是否只有低页有问题
setregs(); uc.mem_write(0x1000, bytes(uc.mem_read(0x1000, 4))); uc.ctl_flush_tb()
print("⑤ 只重写 0x1000：", step(uc, THUNK, 5))
print("\n低端页映射：", [(hex(b), hex(e)) for b, e, p in uc.mem_regions() if b <= 0x3C <= e][:3])
print("0x3C 当前字节：", bytes(uc.mem_read(0x3C, 8)).hex())
