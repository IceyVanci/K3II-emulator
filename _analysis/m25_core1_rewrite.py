# -*- coding: utf-8 -*-
"""M26p：guest 写的代码页取指失败 —— 能不能用 API 整块重写救回来？"""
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
LOW_LEN = 0x3DC0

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

def probe(sc, entry=0x3C, count=1):
    uc = sc.uc
    uc.reg_write(UC_ARM_REG_CPSR, CPSR); uc.reg_write(UC_ARM_REG_SP, SP); uc.reg_write(UC_ARM_REG_LR, LR)
    try:
        uc.emu_start(entry, 0, timeout=1_000_000, count=count)
        err = ""
    except Exception as exc:
        err = " ERR=%r" % (exc,)
    return uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF, err

print("=== 基线：跑 30,000 条后执行 0x3C ===")
sc = make(30_000); sc.uc.ctl_flush_tb()
pc, err = probe(sc)
print("   PC=0x%08X%s" % (pc, err))

print("\n=== 变体 1：整块低端 API 重写（0x0..0x3DBF）后 ===")
sc = make(30_000)
blk = bytes(sc.uc.mem_read(0, LOW_LEN))
sc.uc.mem_write(0, blk)
sc.uc.ctl_flush_tb()
pc, err = probe(sc)
print("   PC=0x%08X%s" % (pc, err))

print("\n=== 变体 2：只重写 0x3C 所在 4KB 页后 ===")
sc = make(30_000)
p4 = bytes(sc.uc.mem_read(0, 0x1000))
sc.uc.mem_write(0, p4)
sc.uc.ctl_flush_tb()
pc, err = probe(sc)
print("   PC=0x%08X%s" % (pc, err))

print("\n=== 变体 3：unmap+map 整页后重写 ===")
sc = make(30_000)
p4 = bytes(sc.uc.mem_read(0, 0x1000))
sc.uc.mem_unmap(0, 0x1000); sc.uc.mem_map(0, 0x1000); sc.uc.mem_write(0, p4)
sc.uc.ctl_flush_tb()
pc, err = probe(sc)
print("   PC=0x%08X%s" % (pc, err))

print("\n=== 变体 4：跑到 30,000 条，但把 0x3C 这条指令换成 4 字节 API 重写 + flush ===")
sc = make(30_000)
w = bytes(sc.uc.mem_read(0x3C, 4))
sc.uc.mem_write(0x3C, w)
sc.uc.ctl_flush_tb()
pc, err = probe(sc)
print("   PC=0x%08X%s  (w=%s)" % (pc, err, w.hex()))

print("\n=== 变体 5：控制组 —— 同一实例里执行 0x3C 之前先执行别处（0x1000）===")
sc = make(30_000)
p104, e104 = probe(sc, 0x1000, 1)
pc, err = probe(sc)
print("   先跑 0x1000 -> PC=0x%08X%s ；再跑 0x3C -> PC=0x%08X%s" % (p104, e104, pc, err))
