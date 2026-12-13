# -*- coding: utf-8 -*-
"""M27b：把第二核自己的页表解出来 —— VA 0x0..0x3C 到底是 fault / XN / 还是可执行？"""
import os, struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
IMGB = os.path.join(HERE, "p0_image.bin"); img = open(IMGB, "rb").read()
BASE = 0x02000000; RESET, HANDOFF, SPIN_LD = 0x02000200, 0xC0001FFC, 0x02000424

host = Cpu(img); host.timer_enable = False
got = {"v": None}
def onw(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host.mu.hook_add(UC_HOOK_MEM_WRITE, onw)
host.run(entry=RESET, max_ins=700_000); host.mu.hook_del(hh)

host2 = Cpu(img); host2.timer_enable = False
sc = SC2.SecondCore(host2, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
uc = sc.uc
cap = {}
st = {"n": 0, "spin": 0, "del": False}
def onc(u, address, size, user):
    st["n"] += 1
    if address == SPIN_LD:
        st["spin"] += 1
        if not st["del"] and st["spin"] >= 2:
            u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
    if address == 0x020B4CD0:
        cap["ttbr"] = u.reg_read(UC_ARM_REG_R0) & 0xFFFFFFFF
    if address == 0x020B4D44:
        cap["sctlr"] = u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF
        cap["n"] = st["n"]
h = uc.hook_add(UC_HOOK_CODE, onc)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
while st["n"] < 20_000:
    r = sc.run(max_ins=min(5_000, 20_000 - st["n"]), timeout_s=60.0)
    if r["reason"] != "count" or r["guard"]: break
uc.hook_del(h)
print("SCTLR 即将写入 = 0x%08X（第 %d 条）" % (cap.get("sctlr", 0), cap.get("n", -1)))
print("位：M=%d A=%d C=%d V(13)=%d Z=%d I=%d  —— M=1 表示**开 MMU**"
      % (cap.get("sctlr", 0) & 1, (cap.get("sctlr", 0) >> 1) & 1, (cap.get("sctlr", 0) >> 2) & 1,
         (cap.get("sctlr", 0) >> 13) & 1, (cap.get("sctlr", 0) >> 11) & 1, (cap.get("sctlr", 0) >> 12) & 1))
ttbr = cap.get("ttbr")
print("TTBR（0x020B4CD0 时 r0）= 0x%08X" % (ttbr or 0))
if ttbr:
    def rd(a):
        try: return struct.unpack("<I", bytes(uc.mem_read(a, 4)))[0]
        except Exception: return None
    l1 = ttbr & 0xFFFFC000
    print("\nL1 表基址 = 0x%08X" % l1)
    for va, name in ((0x0, "0x0"), (0x3C, "0x3C"), (0x40, "0x40"), (0x1000, "0x1000"),
                     (0x00100000, "ITCM 0x00100000"), (0x01000000, "SRAM 0x01000000"),
                     (0x02000000, "ROM 0x02000000"), (0x40000000, "DRAM 0x40000000")):
        idx = va >> 20
        d1 = rd(l1 + idx * 4)
        if d1 is None:
            print("   VA 0x%08X: L1 读不出" % va); continue
        kind = d1 & 3
        if kind == 2:   # section (1MB)
            ap = (d1 >> 10) & 3
            xn = (d1 >> 4) & 1
            print("   VA 0x%08X（%s）：L1=%08X **段(1MB)** PA=0x%08X AP=%d XN=%d"
                  % (va, name, d1, d1 & 0xFFF00000, ap, xn))
        elif kind == 1: # coarse page table
            l2 = d1 & 0xFFFFFC00
            d2 = rd(l2 + ((va >> 12) & 0xFF) * 4)
            if d2 is None:
                print("   VA 0x%08X（%s）：L1=coarse@0x%08X，L2 读不出" % (va, name, l2)); continue
            k2 = d2 & 3
            if k2 == 0:
                print("   VA 0x%08X（%s）：L1=coarse@0x%08X L2=%08X => **fault**" % (va, name, l2, d2))
            elif k2 == 2:
                ap = (d2 >> 4) & 3
                xn = d2 & 1
                print("   VA 0x%08X（%s）：**小页(4KB)** PA=0x%08X AP=%d XN=%d"
                      % (va, name, d2 & 0xFFFFF000, ap, xn))
            elif k2 == 1:
                ap = (d2 >> 4) & 3
                xn = (d2 >> 15) & 1
                print("   VA 0x%08X（%s）：**大页(64KB)** PA=0x%08X AP=%d XN=%d"
                      % (va, name, d2 & 0xFFFF0000, ap, xn))
            else:
                print("   VA 0x%08X（%s）：L2=%08X（保留）" % (va, name, d2))
        else:
            print("   VA 0x%08X（%s）：L1=%08X => **fault/保留**" % (va, name, d1))
