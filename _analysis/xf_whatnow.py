# -*- coding: utf-8 -*-
"""X-12：检查点恢复后，机器到底在跑什么？——PC 直方图 + 当前上下文。"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_CPSR
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(root, "_checkpoints", "boot.k3s")
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
mu = cpu.mu
print("恢复后：PC=0x%08X SP=0x%08X CPSR=0x%08X ins=%d ticks=%d wfi=%d"
      % (mu.reg_read(UC_ARM_REG_PC), mu.reg_read(UC_ARM_REG_SP),
         mu.reg_read(UC_ARM_REG_CPSR), cpu.ins, cpu.timer_ticks, cpu.wfi_count))
print("timer_enable=%s  timer_period=%s  line_enabled(29)=%s"
      % (cpu.timer_enable, cpu.timer.timer_period() if cpu.timer else None,
         cpu.timer.line_enabled(29) if cpu.timer else None))
hist = collections.Counter()
seq = []
def on_c(u, address, size, user):
    hist[address] += 1
    if len(seq) < 400: seq.append(address)
cpu.timer_enable = True
h = mu.hook_add(UC_HOOK_CODE, on_c)
cpu._stop_reason = ""
for _ in range(6):
    cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 2000)
    if cpu.ins > 0 and cpu._stop_reason in ("strict-unknown-access","uc-error"): break
mu.hook_del(h)
print("跑了 %d 条，停止=%s，PC=0x%08X SP=0x%08X ticks=%d"
      % (cpu.ins, cpu._stop_reason, mu.reg_read(UC_ARM_REG_PC), mu.reg_read(UC_ARM_REG_SP), cpu.timer_ticks))
print()
print("== PC 出现次数 Top 24 ==")
for pc, n in hist.most_common(24):
    print("   0x%08X  %d" % (pc, n))
print()
print("== 前 120 条 PC 序列 ==")
print("  " + " ".join("%08X" % p for p in seq[:120]))
