# -*- coding: utf-8 -*-
"""第二核"落进零页"前最后 24 条 PC —— 看它是从哪儿跳到 0 的。"""
import collections, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2

IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
RESET, HANDOFF, SPIN_LD = 0x02000200, 0xC0001FFC, 0x02000424
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
img = open(IMG, "rb").read()

def dis1(addr):
    if not (BASE <= addr < BASE + len(img)):
        return "（不在镜像里）"
    i = next(md.disasm(img[addr - BASE: addr - BASE + 4], addr), None)
    return "%-7s %s" % (i.mnemonic, i.op_str) if i else "??"

def main():
    host = Cpu(img); host.timer_enable = False
    got = {"v": None}
    def on_w(u, a, address, size, value, user):
        if address <= HANDOFF < address + size and value:
            got["v"] = value & 0xFFFFFFFF
    host.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    host.run(entry=RESET, max_ins=700_000)

    sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
    uc = sc.uc
    ring = collections.deque(maxlen=24)
    st = {"n": 0, "spin": 0, "del": False}
    def on_code(u, address, size, user):
        st["n"] += 1
        ring.append(address)
        if address == SPIN_LD:
            st["spin"] += 1
            if not st["del"] and st["spin"] >= 2:
                u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
    uc.hook_add(UC_HOOK_CODE, on_code)
    sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
    while st["n"] < 1_200_000:
        r = sc.run(max_ins=100_000, timeout_s=60.0)
        if r["reason"] != "count" or r["guard"]:
            break
    print("真实 %d 条；停止 reason=%r guard=%r pc=0x%08X"
          % (st["n"], r["reason"], r["guard"], r["pc"]))
    print("寄存器：SP=0x%08X LR=0x%08X r0=0x%08X r1=0x%08X r2=0x%08X r3=0x%08X"
          % tuple(uc.reg_read(x) & 0xFFFFFFFF for x in
                  (UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1,
                   UC_ARM_REG_R2, UC_ARM_REG_R3)))
    print("最后 24 条 PC（从旧到新）：")
    for a in ring:
        print("   0x%08X  %s" % (a, dis1(a)))

main()
