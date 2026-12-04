# -*- coding: utf-8 -*-
"""R-13：第二核的 SVC 参数长什么样？—— 特别是 #2（调了 803 次）。
做法：在分派器入口 0x020B4EC4 挂代码钩子，记录 (lr-4 处的 SVC 指令, r0..r3)。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1,
                               UC_ARM_REG_R2, UC_ARM_REG_R3)
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
WIN = (0xC0000000, 0xC0010000); DRAM = (0x40000000, 0x40C00000)
DISPATCH = 0x020B4EC4
cpu = Cpu(data, mode="strict", with_devices=True); cpu.timer_enable = True
cpu._stop_reason = ""; cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1]-WIN[0])))
core.uc.mem_write(DRAM[0], bytes(cpu.mu.mem_read(DRAM[0], DRAM[1]-DRAM[0])))
recs = []
kinds = collections.Counter()
def on_c(u, address, size, user):
    lr = u.reg_read(UC_ARM_REG_LR)
    try:
        w = int.from_bytes(bytes(u.mem_read(lr - 4, 4)), "little")
    except Exception:
        w = -1
    imm = w & 0xFFFFFF if w >= 0 else -1
    r = [u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1),
         u.reg_read(UC_ARM_REG_R2), u.reg_read(UC_ARM_REG_R3)]
    kinds[imm] += 1
    if len(recs) < 60:
        recs.append((imm, lr, r))
core.uc.hook_add(UC_HOOK_CODE, on_c, begin=DISPATCH, end=DISPATCH + 4)
for _ in range(80):
    core.run(max_ins=20_000, timeout_s=10.0)
print("SVC 号分布: %s" % dict(kinds))
print()
print("前 40 次调用的参数:")
for imm, lr, r in recs[:40]:
    print("   svc#%-3d lr=0x%08X r0=0x%08X r1=0x%08X r2=0x%08X r3=0x%08X"
          % (imm, lr, r[0], r[1], r[2], r[3]))
print()
print("有没有任何一次参数落在 0x40008000-0x40009000？")
hit = [x for x in recs if any(0x40008000 <= v < 0x40009000 for v in x[2])]
print("   %d 次 %s" % (len(hit), [(x[0], ["0x%08X" % v for v in x[2]]) for x in hit[:5]]))
