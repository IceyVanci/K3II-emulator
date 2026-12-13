# -*- coding: utf-8 -*-
"""M26j：在真机状态里单步执行 thunk，逐步定位到底是哪一步 abort、哪条指令。"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from unicorn import UC_HOOK_INTR, UC_HOOK_MEM_UNMAPPED, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
IMGB = os.path.join(HERE, "p0_image.bin"); img = open(IMGB, "rb").read()
BASE = 0x02000000; RESET, HANDOFF = 0x02000200, 0xC0001FFC
THUNK = 0x0100F3A8
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

host = Cpu(img); host.timer_enable = False
got = {"v": None}
def onw(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host.mu.hook_add(UC_HOOK_MEM_WRITE, onw)
host.run(entry=RESET, max_ins=700_000); host.mu.hook_del(hh)
sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc"); uc = sc.uc
from unicorn import UC_HOOK_CODE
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
print("停在 thunk：第 %d 条" % st["n"])

ev = []
uc.hook_add(UC_HOOK_INTR, lambda u, n, x: (ev.append(("intr", n, u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF)), True)[1])
uc.hook_add(UC_HOOK_MEM_UNMAPPED, lambda u, acc, ad, sz, v, x: (ev.append(("unmapped", acc, ad)), False)[1])

def dis_at(a):
    try:
        b = bytes(uc.mem_read(a, 4))
    except Exception:
        return "（读不出）"
    for i in md.disasm(b, a):
        return "%s %s" % (i.mnemonic, i.op_str)
    return b.hex()

uc.ctl_flush_tb()
pc = THUNK
print("单步（每次 count=1）：")
for k in range(14):
    before = pc
    try:
        uc.emu_start(pc, 0, timeout=1_000_000, count=1)
        errs = ""
    except Exception as exc:
        errs = " ERR=%r" % (exc,)
    pc = uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
    print("  #%02d 0x%08X  %-24s -> PC=0x%08X%s%s"
          % (k, before, dis_at(before), pc, (" 事件=" + repr(ev[-3:])) if ev else "", errs))
    ev.clear()
    if pc == before: 
        print("     （PC 未前进，停止）"); break
