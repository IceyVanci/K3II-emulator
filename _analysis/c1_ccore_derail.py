# -*- coding: utf-8 -*-
"""C-1：第二核到底在哪一步跑飞？

做法：从复位跑到 A9 释放第二核之后（ins≈700,000），构造 SecondCore，
然后小步长（2000 条）推进，打印每一步的 PC；一旦 PC 离开镜像区就停，
并把最后 60 条 PC 打出来定位断点。
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
WIN_LO, WIN_HI = 0xC0000000, 0xC0010000
REL, RELVAL = 0xC0001FFC, 0xA55A5AA5

cpu = Cpu(data, mode="strict", with_devices=True)
cpu.timer_enable = True
st = {"released": None, "core": None}
def on_w(u, access, address, size, value, user):
    if address == REL and value == RELVAL and st["released"] is None:
        st["released"] = cpu.ins
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=700_000)
print("A9 到 ins=%d，释放记录=%s" % (cpu.ins, st["released"]))
# 让 A9 再走一点，确保 magic 已经写进内存
cpu.run(entry=cpu.mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 300_000)
print("A9 到 ins=%d；此时 [0xC0001FFC] = 0x%08X"
      % (cpu.ins, int.from_bytes(bytes(cpu.mu.mem_read(REL, 4)), "little")))

core = SecondCore(cpu)
core.reset()
core.uc.mem_write(WIN_LO, bytes(cpu.mu.mem_read(WIN_LO, WIN_HI - WIN_LO)))
print("第二核就绪；它看到 [0xC0001FFC] = 0x%08X"
      % int.from_bytes(bytes(core.uc.mem_read(REL, 4)), "little"))

ring = collections.deque(maxlen=120)
def on_c(u, address, size, user):
    ring.append((core.ins + 0, address))
core.uc.hook_add(UC_HOOK_CODE, on_c, begin=0x00000000, end=0xFFFFFFFF)

total = 0
for step in range(1, 400):
    r = core.run(max_ins=2000, timeout_s=8.0)
    total += 2000
    pc = r["pc"]
    in_img = 0x02000000 <= pc < 0x03000000
    tag = "" if in_img else "  <<< 离开镜像"
    if step <= 40 or not in_img or r["reason"] != "count":
        print("  step=%-3d pc=0x%08X reason=%-10s svc=%s%s"
              % (step, pc, r["reason"], dict(list(r["svc"].items())[:4]), tag), flush=True)
    if not in_img:
        break
print()
print("最后 60 条 PC（去重连续段）:")
prev = None
for ins, pc in list(ring)[-120:]:
    mark = "" if prev is not None and pc == prev + 4 else "  <-"
    prev = pc
    print("   pc=0x%08X%s" % (pc, mark))
