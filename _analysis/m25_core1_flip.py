# -*- coding: utf-8 -*-
"""M26s：精确定位「低端页从第几条起取指失败」，并抓翻转点前后的执行现场。"""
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

host = Cpu(img); host.timer_enable = False
host.mu.mem_write(HANDOFF, got["v"].to_bytes(4, "little"))
sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
uc = sc.uc
st = {"n": 0, "spin": 0, "del": False, "ring": []}
def onc(u, address, size, user):
    st["n"] += 1
    if address == 0x02000424:
        st["spin"] += 1
        if not st["del"] and st["spin"] >= 2:
            u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
    st["ring"].append(address)
    if len(st["ring"]) > 8: st["ring"].pop(0)
h = uc.hook_add(UC_HOOK_CODE, onc)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET

def probe():
    uc.reg_write(UC_ARM_REG_CPSR, CPSR); uc.reg_write(UC_ARM_REG_SP, SP); uc.reg_write(UC_ARM_REG_LR, LR)
    seen = []
    hp = uc.hook_add(UC_HOOK_CODE, lambda u, a, s, x: (seen.append(a), u.emu_stop() if len(seen) >= 1 else None))
    try:
        uc.emu_start(0x3C, 0, timeout=500_000, count=1)
    except Exception:
        pass
    uc.hook_del(hp)
    return uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF

prev_ok = None
flip = None
while st["n"] < 32_000:
    n = min(500, 32_000 - st["n"])
    r = sc.run(max_ins=n, timeout_s=60.0)
    if r["reason"] != "count" or r["guard"]: break
    pc = probe()
    ok = False
    try:
        ok = (pc == 0x40)
    except Exception:
        pass
    # 判定：如果取指成功，PC 应该走到 0x40（push 执行完）
    if prev_ok is not None and prev_ok != ok:
        flip = st["n"]
        print("翻转点：在第 %d 条附近，%r -> %r（PC=0x%08X）" % (st["n"], prev_ok, ok, pc))
        print("  翻转前最后 8 条 PC：%r" % ([hex(a) for a in st["ring"]],))
        break
    prev_ok = ok
uc.hook_del(h)
if flip is None:
    print("扫描完 32,000 条没找到翻转点（最后 ok=%r）" % (prev_ok,))
