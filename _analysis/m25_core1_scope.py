# -*- coding: utf-8 -*-
"""M26q：范围判定 —— 跑 30,000 条后，哪些"guest 写过的页"不能取指？"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
IMGB = os.path.join(HERE, "p0_image.bin"); img = open(IMGB, "rb").read()
BASE = 0x02000000; RESET, HANDOFF = 0x02000200, 0xC0001FFC
CPSR, SP, LR = 0x20000010, 0x40032E7C, 0x0203E1BC

host0 = Cpu(img); host0.timer_enable = False
got = {"v": None}
def onw(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host0.mu.hook_add(UC_HOOK_MEM_WRITE, onw)
host0.run(entry=RESET, max_ins=700_000); host0.mu.hook_del(hh)

def make(stop_ins):
    host = Cpu(img); host.timer_enable = False
    host.mu.mem_write(HANDOFF, got["v"].to_bytes(4, "little"))
    sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
    st = {"n": 0, "spin": 0, "del": False}
    def onc(u, address, size, user):
        st["n"] += 1
        if address == 0x02000424:
            st["spin"] += 1
            if not st["del"] and st["spin"] >= 2:
                u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
    h = sc.uc.hook_add(UC_HOOK_CODE, onc)
    sc.reset(); sc.uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
    while st["n"] < stop_ins:
        r = sc.run(max_ins=min(20_000, stop_ins - st["n"]), timeout_s=60.0)
        if r["reason"] != "count" or r["guard"]: break
    sc.uc.hook_del(h)
    return sc

sc = make(30_000); uc = sc.uc; uc.ctl_flush_tb()

def try_at(addr, count=1, label=""):
    uc.reg_write(UC_ARM_REG_CPSR, CPSR); uc.reg_write(UC_ARM_REG_SP, SP); uc.reg_write(UC_ARM_REG_LR, LR)
    seen = []
    h = uc.hook_add(UC_HOOK_CODE, lambda u, a, s, x: (seen.append(a), u.emu_stop() if len(seen) >= count else None))
    try:
        uc.emu_start(addr, 0, timeout=1_000_000, count=count); err = ""
    except Exception as exc:
        err = " ERR=%r" % (exc,)
    uc.hook_del(h)
    try:
        b = bytes(uc.mem_read(addr, 4)).hex()
    except Exception:
        b = "??"
    print("   %-34s 0x%08X bytes=%s 执行=%r PC=0x%08X%s"
          % (label, addr, b, [hex(x) for x in seen], uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF, err))

print("=== 跑 30,000 条后：各类页能否取指 ===")
try_at(0x02000200, 1, "ROM（构造时 mem_write）")
try_at(0x00000010, 1, "低端 0x10（init#00 vit 写）")
try_at(0x0000003C, 1, "低端 0x3C（init#00 写）")
try_at(0x00001000, 1, "低端 0x1000（init#00 写）")
try_at(0x00102800, 1, "ITCM 0x00102800（init#01 写）")
try_at(0x00103094, 1, "ITCM 0x00103094（init#02 写）")
try_at(0x00103188, 1, "ITCM 0x00103188（init#06 写）")
try_at(0x01002400, 1, "代码SRAM 0x01002400（init#05 写）")
try_at(0x40004000, 1, "DRAM 0x40004000（init#03 写）")

print("\n=== 对照：跑到 10,000 条（拷贝之前）===")
sc2 = make(10_000); uc = sc2.uc; uc.ctl_flush_tb()
try_at(0x0000003C, 1, "低端 0x3C")
try_at(0x00000010, 1, "低端 0x10")

print("\n=== 低端页里究竟写了什么（前 64 字节）===")
print("   " + bytes(uc.mem_read(0, 0x40)).hex())
