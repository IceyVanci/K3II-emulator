# -*- coding: utf-8 -*-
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

IMG = os.path.join(HERE, "p0_image.bin")
RESET, HANDOFF, SPIN, TARGET = 0x02000200, 0xC0001FFC, 0x02000424, 0x001027F4
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
img = open(IMG, "rb").read(); BASE = 0x02000000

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
ring = collections.deque(maxlen=10)
st = {"n": 0, "spin": 0, "del": False, "hit": False}
def on_code(u, address, size, user):
    st["n"] += 1
    if address == SPIN:
        st["spin"] += 1
        if not st["del"] and st["spin"] >= 2:
            u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
    if address == TARGET and not st["hit"]:
        st["hit"] = True
        regs = [u.reg_read(r) & 0xFFFFFFFF for r in
                (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                 UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_CPSR)]
        print("首次到达 0x%08X：ins=%d" % (TARGET, st["n"]))
        print("  r0=0x%08X r1=0x%08X r2=0x%08X r3=0x%08X" % tuple(regs[:4]))
        print("  sp=0x%08X lr=0x%08X cpsr=0x%08X（T 位=%d）" % (regs[4], regs[5], regs[6], (regs[6] >> 5) & 1))
        print("  前 10 条 PC：")
        for a in ring:
            print("     0x%08X  %s" % (a, dis1(a)))
        u.emu_stop()
    ring.append(address)
uc.hook_add(UC_HOOK_CODE, on_code)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
while st["n"] < 1_200_000 and not st["hit"]:
    r = sc.run(max_ins=100_000, timeout_s=60.0)
    if r["reason"] != "count" or r["guard"]:
        print("停止 reason=%r guard=%r pc=0x%08X（未到目标）" % (r["reason"], r["guard"], r["pc"]))
        break
