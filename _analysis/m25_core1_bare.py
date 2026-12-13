# -*- coding: utf-8 -*-
"""M26n：不带任何钩子跑那两条指令，让 Unicorn 自己报错码。"""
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
THUNK = 0x0100F3A8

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
print("停在 thunk：第 %d 条" % st["n"])
cpsr, sp, lr = 0x20000010, 0x40032E7C, 0x0203E1BC

def bare(entry, count, label, mode_cpsr=None):
    uc.reg_write(UC_ARM_REG_CPSR, mode_cpsr if mode_cpsr is not None else cpsr)
    uc.reg_write(UC_ARM_REG_SP, sp); uc.reg_write(UC_ARM_REG_LR, lr)
    pc0 = entry
    try:
        uc.emu_start(entry, 0, timeout=2_000_000, count=count)
        msg = "(无异常)"
    except UcError_ as exc:  # noqa
        msg = "%r" % (exc,)
    except Exception as exc:
        msg = "%s: %r" % (type(exc).__name__, exc)
    pc1 = uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
    print("  %-28s entry=0x%08X -> PC=0x%08X  %s" % (label, pc0, pc1, msg))

UcError_ = unicorn.UcError
print("\n=== 不带钩子（只剩 SecondCore 自带钩子）===")
for e, n, lab in ((0x40, 1, "0x40 一条"), (0x40, 2, "0x40 两条"),
                  (0x3C, 1, "0x3C 一条"), (0x3C, 2, "0x3C 两条"),
                  (0x44, 1, "0x44 一条"), (0x48, 1, "0x48 一条"),
                  (0x0100F564, 2, "SRAM 目标两条")):
    bare(e, n, lab)

print("\n=== 同样的地址用 SVC 模式（0x13|0xC0）===")
for e, n, lab in ((0x40, 1, "0x40 一条"), (0x3C, 2, "0x3C 两条")):
    bare(e, n, lab, mode_cpsr=0x13 | 0xC0)

print("\n=== 0x3C..0x60 的实际字节 ===")
print("  " + bytes(uc.mem_read(0x3C, 0x28)).hex())
print("=== 该页是否在 mem_regions 里（含权限）===")
for b, e, p in uc.mem_regions():
    if b <= 0x3C <= e:
        print("  0x%08X-0x%08X prot=%s" % (b, e, p))
