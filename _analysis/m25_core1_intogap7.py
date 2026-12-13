# -*- coding: utf-8 -*-
"""M26g：在 SecondCore 实例里复现「0x3C prefetch abort」，并逐步剥差异。"""
import os, struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from unicorn import UC_HOOK_CODE, UC_HOOK_INTR, UC_HOOK_MEM_UNMAPPED
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
IMGB = os.path.join(HERE, "p0_image.bin"); img = open(IMGB, "rb").read()
BASE = 0x02000000; LOW_SRC, LOW_LEN = 0x020D541C, 0x3DC0
RESET, HANDOFF = 0x02000200, 0xC0001FFC

def mk(host):
    return SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")

def run_at(uc, entry, cpsr, sp, lr, count=8):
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
    uc.reg_write(UC_ARM_REG_CPSR, cpsr); uc.reg_write(UC_ARM_REG_SP, sp); uc.reg_write(UC_ARM_REG_LR, lr)
    try:
        uc.emu_start(entry, 0, timeout=3_000_000, count=count)
        err = None
    except Exception as exc:
        err = repr(exc)
    for h in hs:
        try: uc.hook_del(h)
        except Exception: pass
    return seen, ev, err

print("=== A) 纯 SecondCore 实例 + 手工填低端，直接跑 0x0100F3A8 ===")
host = Cpu(img); host.timer_enable = False
sc = mk(host); uc = sc.uc
uc.mem_write(0x00000000, img[LOW_SRC - BASE: LOW_SRC - BASE + LOW_LEN])
uc.mem_write(0x40000000, b"\x00" * 0x1000)
seen, ev, err = run_at(uc, 0x0100F3A8, 0x20000010, 0x40032E7C, 0x0203E1BC)
print("   执行=%r 事件=%r err=%s" % ([hex(a) for a in seen], ev, err))

print("\n=== B) 同样但 CPSR 用 SVC 模式 ===")
sc = mk(host); uc = sc.uc
uc.mem_write(0x00000000, img[LOW_SRC - BASE: LOW_SRC - BASE + LOW_LEN])
uc.mem_write(0x40000000, b"\x00" * 0x1000)
seen, ev, err = run_at(uc, 0x0100F3A8, 0x13 | 0xC0, 0x40032E7C, 0x0203E1BC)
print("   执行=%r 事件=%r err=%s" % ([hex(a) for a in seen], ev, err))

print("\n=== C) 真跑一遍（跑到 0x0100F3A8 当刻）再检查低端可执行性 ===")
host = Cpu(img); host.timer_enable = False
got = {"v": None}
def onw(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host.mu.hook_add(UC_HOOK_MEM_WRITE, onw)
host.run(entry=RESET, max_ins=700_000); host.mu.hook_del(hh)
sc = mk(host); uc = sc.uc
st = {"n": 0, "spin": 0, "del": False, "hit": False}
def onc(u, address, size, user):
    st["n"] += 1
    if address == 0x02000424:
        st["spin"] += 1
        if not st["del"] and st["spin"] >= 2:
            u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
    if address == 0x0100F3A8 and not st["hit"]:
        st["hit"] = True
        u.emu_stop()
h = uc.hook_add(UC_HOOK_CODE, onc)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
while st["n"] < 1_300_000 and not st["hit"]:
    r = sc.run(max_ins=100_000, timeout_s=90.0)
    if r["reason"] != "count" or r["guard"]: break
uc.hook_del(h)
print("   命中=%s 条数=%d PC=0x%08X" % (st["hit"], st["n"], uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF))
print("   0x3C 内容=%s" % uc.mem_read(0x3C, 8).hex())
print("   0x00100000 内容=%s" % bytes(uc.mem_read(0x00100000, 8)).hex())
# 此刻在"真机状态"下手工执行 0x3C
cpsr = uc.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF
sp = uc.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF
lr = uc.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF
seen, ev, err = run_at(uc, 0x3C, cpsr, sp, lr, count=8)
print("   真机状态执行 0x3C：cpsr=0x%08X sp=0x%08X 执行=%r 事件=%r err=%s"
      % (cpsr, sp, [hex(a) for a in seen], ev, err))
