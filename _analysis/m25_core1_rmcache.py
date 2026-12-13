# -*- coding: utf-8 -*-
"""M26x：试 Unicorn 的定向 TB 失效 uc.ctl_remove_cache()，看能不能救回低端页。"""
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

host = Cpu(img); host.timer_enable = False
sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
uc = sc.uc
print("可用 ctl 方法：%r" % [m for m in dir(uc) if "ctl" in m.lower()])
st = {"n": 0, "spin": 0, "del": False}
def onc(u, address, size, user):
    st["n"] += 1
    if address == SPIN_LD:
        st["spin"] += 1
        if not st["del"] and st["spin"] >= 2:
            u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
h = uc.hook_add(UC_HOOK_CODE, onc)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
while st["n"] < 30_000:
    r = sc.run(max_ins=min(5_000, 30_000 - st["n"]), timeout_s=60.0)
    if r["reason"] != "count" or r["guard"]: break
uc.hook_del(h)
print("跑到 %d 条" % st["n"])

def probe(tag):
    uc.reg_write(UC_ARM_REG_CPSR, CPSR); uc.reg_write(UC_ARM_REG_SP, SP)
    seen = []
    hp = uc.hook_add(UC_HOOK_CODE, lambda u, a, s, x: (seen.append(a), u.emu_stop() if len(seen) >= 2 else None))
    try:
        uc.emu_start(0x3C, 0, timeout=500_000, count=2); err = ""
    except Exception as exc:
        err = " ERR=%r" % (exc,)
    uc.hook_del(hp)
    print("   %-40s 执行=%r PC=0x%08X%s" % (tag, [hex(a) for a in seen],
                                            uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF, err))

probe("① 直接")
uc.ctl_flush_tb(); probe("② ctl_flush_tb")
if hasattr(uc, "ctl_remove_cache"):
    for lo, hi, tag in ((0, 0x1000, "0..0x1000"), (0, 0x10000, "0..0x10000"), (0x3C, 0x40, "只有 0x3C/0x40")):
        try:
            uc.ctl_remove_cache(lo, hi)
            probe("③ ctl_remove_cache(%s)" % tag)
        except Exception as exc:
            print("   ctl_remove_cache(%s) 失败：%r" % (tag, exc))
else:
    print("   本版没有 ctl_remove_cache")
# 对照：同一条指令在别的地址（0x1000）能不能执行
uc.reg_write(UC_ARM_REG_CPSR, CPSR); uc.reg_write(UC_ARM_REG_SP, SP)
seen = []
hp = uc.hook_add(UC_HOOK_CODE, lambda u, a, s, x: (seen.append(a), u.emu_stop() if len(seen) >= 2 else None))
uc.emu_start(0x1000, 0, timeout=500_000, count=2); uc.hook_del(hp)
print("   对照 0x1000 执行=%r PC=0x%08X" % ([hex(a) for a in seen], uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF))
