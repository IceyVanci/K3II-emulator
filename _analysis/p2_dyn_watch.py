
# -*- coding: utf-8 -*-
"""P-2：这些「调度关键点」在真实基线里到底会不会被执行到？"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
WATCH = {0x02137C20: "切换调用点A", 0x0213921C: "切换调用点B", 0x0213D20C: "上下文保存本体",
         0x0213EC4C: "make-ready调用A", 0x0213ED38: "make-ready调用B",
         0x02151A30: "空闲循环", 0x021365E0: "唤醒处理"}
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
hits = collections.Counter()
def hook(u, address, size, user):
    n = WATCH.get(address)
    if n: hits[n] += 1
h = uc.hook_add(UC_HOOK_CODE, hook)
cpu._stop_reason = ""
cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 1_000_000)
uc.hook_del(h)
print("跑了 100 万条，停止原因 = %s，PC=0x%08X" % (cpu._stop_reason, uc.reg_read(UC_ARM_REG_PC)))
print()
for a, n in WATCH.items():
    print("  0x%08X %-16s 命中 %d 次" % (a, n, hits.get(n, 0)))
