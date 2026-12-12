# -*- coding: utf-8 -*-
"""第二核第一次进入 0x00100000-0x001027FF（未被 init 表填充的 ITCM 区间）时的现场。"""
import collections, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                               UC_ARM_REG_SP)
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

IMG = os.path.join(HERE, "p0_image.bin"); BASE = 0x02000000
RESET, HANDOFF, SPIN = 0x02000200, 0xC0001FFC, 0x02000424
LO, HI = 0x00100000, 0x00102800
img = open(IMG, "rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

def dis1(a):
    if not (BASE <= a < BASE + len(img)):
        return "（非镜像地址）"
    i = next(md.disasm(img[a-BASE:a-BASE+4], a), None)
    return "%-7s %s" % (i.mnemonic, i.op_str) if i else "??"

host = Cpu(img); host.timer_enable = False
got = {"v": None}
def on_w(u, ac, addr, size, value, user):
    if addr <= HANDOFF < addr + size and value:
        got["v"] = value & 0xFFFFFFFF
host.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
host.run(entry=RESET, max_ins=700_000)

sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
uc = sc.uc
ring = collections.deque(maxlen=14)
st = {"n": 0, "spin": 0, "del": False, "hit": False}
def on_code(u, address, size, user):
    st["n"] += 1
    if address == SPIN:
        st["spin"] += 1
        if not st["del"] and st["spin"] >= 2:
            u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
    if not st["hit"] and LO <= address < HI:
        st["hit"] = True
        r = [u.reg_read(x) & 0xFFFFFFFF for x in
             (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_CPSR)]
        print("首次进入未填充 ITCM：0x%08X  ins=%d" % (address, st["n"]))
        print("  r0=0x%08X r1=0x%08X r2=0x%08X r3=0x%08X" % tuple(r[:4]))
        print("  sp=0x%08X lr=0x%08X cpsr=0x%08X" % (r[4], r[5], r[6]))
        print("  前 14 条 PC：")
        for a in ring:
            print("     0x%08X  %s" % (a, dis1(a)))
        u.emu_stop()
    ring.append(address)
uc.hook_add(UC_HOOK_CODE, on_code)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
while st["n"] < 1_200_000 and not st["hit"]:
    res = sc.run(max_ins=100_000, timeout_s=60.0)
    if res["reason"] != "count" or res["guard"]:
        print("停止 reason=%r guard=%r pc=0x%08X（没进未填充区）" % (res["reason"], res["guard"], res["pc"]))
        break
