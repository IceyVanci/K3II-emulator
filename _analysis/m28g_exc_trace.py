# -*- coding: utf-8 -*-
"""E47 探路（**未收敛，仅留档，不用于任何结论**）：
   exc 模式下第一次 pabt 投递之后，第二核跑到哪（含交班字投递）。

   ⚠ 为什么没收敛：投递之后进入 secondcore.py 注释里记录的"fault 重试不触发代码钩子"状态，
   自有的指令计数器不前进（一次 run 卡了 18 分钟），因此在 21:05 止损。
   要接着做，先解决"异常投递后 PC 前进但仍报同一 fault"的计数问题，再谈 fatal-halt 语义。
"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_HOOK_INTR
from unicorn.arm_const import *
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
IMGB = os.path.join(HERE, "p0_image.bin"); img = open(IMGB, "rb").read()
BASE = 0x02000000; RESET, HANDOFF, SPIN_LD = 0x02000200, 0xC0001FFC, 0x02000424
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

host = Cpu(img); host.timer_enable = False
got = {"v": None}
def onw(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host.mu.hook_add(UC_HOOK_MEM_WRITE, onw)
host.run(entry=RESET, max_ins=700_000); host.mu.hook_del(hh)
print("交班字 = 0x%08X" % (got["v"] or 0))

host2 = Cpu(img); host2.timer_enable = False
sc = SC2.SecondCore(host2, entry=RESET, sp=0xC0008000, svc_entry="exc")
uc = sc.uc
st = {"n": 0, "spin": 0, "del": False, "first": None, "seq": [], "faults": []}
def onc(u, address, size, user):
    st["n"] += 1
    if address == SPIN_LD:
        st["spin"] += 1
        if not st["del"] and st["spin"] >= 2:
            u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
    if st["first"] is not None:
        if len(st["seq"]) < 40:
            st["seq"].append((address, u.reg_read(UC_ARM_REG_CPSR) & 0x1F,
                              u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF))
        else:
            u.emu_stop()
    if st["n"] >= 419_000 and st["first"] is None:
        u.emu_stop()
def oni(u, intno, user):
    if len(st["faults"]) < 8:
        st["faults"].append((st["n"], intno, u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
                             u.reg_read(UC_ARM_REG_CPSR) & 0x1F))
    if intno == 3 and st["first"] is None:
        st["first"] = st["n"]
    if len(st["faults"]) >= 8 and st["first"] is not None and len(st["seq"]) >= 40:
        u.emu_stop()
    return None
h1 = uc.hook_add(UC_HOOK_CODE, onc); h2 = uc.hook_add(UC_HOOK_INTR, oni)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
while st["n"] < 419_000 and not (len(st["seq"]) >= 40):
    r = sc.run(max_ins=min(5_000, 419_000 - st["n"]), timeout_s=60.0)
    if r["reason"] not in ("count",) or (r["guard"] and st["n"] < 419_000):
        break
uc.hook_del(h1); uc.hook_del(h2)
print("条数=%d 停因=%r 首次 pabt=%r" % (st["n"], r["reason"], st["first"]))
print("\n前 8 次异常（条数, intno, PC, mode）：")
for f in st["faults"]:
    print("   ", f[0], f[1], hex(f[2]), "mode=0x%02X" % f[3])
print("\n首次 pabt 之后的执行（前 40 条）：")
for pc, mode, lr in st["seq"][:40]:
    try:
        b = bytes(uc.mem_read(pc, 4))
        txt = next((("%s %s" % (i.mnemonic, i.op_str)) for i in md.disasm(b, pc)), "??")
    except Exception:
        txt = "??"
    print("   0x%08X mode=0x%02X LR=0x%08X  %s" % (pc, mode, lr, txt))
