# -*- coding: utf-8 -*-
"""M26t：把 30,000 条那一刻的内存整体搬到"新实例"，看 0x3C 能不能执行。
   把「内存内容」与「实例内部状态」分开。"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
import unicorn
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

host = Cpu(img); host.timer_enable = False
host.mem_write if False else None
host.mu.mem_write(HANDOFF, got["v"].to_bytes(4, "little"))
sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
uc = sc.uc
st = {"n": 0, "spin": 0, "del": False}
def onc(u, address, size, user):
    st["n"] += 1
    if address == 0x02000424:
        st["spin"] += 1
        if not st["del"] and st["spin"] >= 2:
            u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
h = uc.hook_add(UC_HOOK_CODE, onc)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
while st["n"] < 30_000:
    r = sc.run(max_ins=min(10_000, 30_000 - st["n"]), timeout_s=60.0)
    if r["reason"] != "count" or r["guard"]: break
uc.hook_del(h)
print("A 实例跑到 %d 条" % st["n"])

regions = []
for b, e, p in uc.mem_regions():
    n = e + 1 - b
    try:
        data = bytes(uc.mem_read(b, n))
    except Exception:
        continue
    regions.append((b, n, p, data))
print("  内存区 %d 块，共 %.1f MB" % (len(regions), sum(len(d) for _, _, _, d in regions) / 1e6))

def probe(ucx, tag):
    ucx.reg_write(UC_ARM_REG_CPSR, CPSR); ucx.reg_write(UC_ARM_REG_SP, SP); ucx.reg_write(UC_ARM_REG_LR, LR)
    seen = []
    hp = ucx.hook_add(UC_HOOK_CODE, lambda u, a, s, x: (seen.append(a), u.emu_stop() if len(seen) >= 1 else None))
    try:
        ucx.emu_start(0x3C, 0, timeout=1_000_000, count=1); err = ""
    except Exception as exc:
        err = " ERR=%r" % (exc,)
    ucx.hook_del(hp)
    print("  %-18s 执行=%r PC=0x%08X%s"
          % (tag, [hex(a) for a in seen], ucx.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF, err))

print("\nA 实例自己："); probe(uc, "A（原实例）")

print("\nB 实例（新 Unicorn，只搬内存）：")
ub = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
for b, n, p, data in regions:
    try:
        ub.mem_map(b, n)
        ub.mem_write(b, data)
    except Exception as exc:
        print("   map 失败 0x%08X: %r" % (b, exc))
ub.ctl_flush_tb()
probe(ub, "B（新实例）")

print("\nC 实例（新 SecondCore，只搬内存）：")
host2 = Cpu(img); host2.timer_enable = False
sc2 = SC2.SecondCore(host2, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
uc3 = sc2.uc
for b, n, p, data in regions:
    try:
        uc3.mem_write(b, data)
    except Exception:
        pass
uc3.ctl_flush_tb()
probe(uc3, "C（SecondCore）")
