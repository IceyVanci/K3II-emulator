
# -*- coding: utf-8 -*-
"""内存诊断 v2：每步之间 sleep，好让外部采样器抓到常驻内存曲线。"""
import sys, os, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
def mark(s):
    print("[MARK] %s  t=%.1f" % (s, time.time()), flush=True)
    time.sleep(2.0)

mark("A 起手")
from k3ii.engine import snapshot as S
mark("B 导入完")
img = open(os.path.join(here, "p0_image.bin"), "rb").read()
cpu, _ = S.restore(img, S.read(os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")),
                   mode="strict", with_devices=True)
mark("C restore 完")
uc = cpu.mu
cpu._stop_reason = ""
cpu.run(max_ins=cpu.ins + 50_000)
mark("D A9 跑 5 万条后")
from k3ii.engine.dualcore import SecondCore
core = SecondCore(cpu, entry=0x02020100, sp=0xC0008000, cpsr=0x13 | 0xC0)
mark("E SecondCore 建好")
for rnd in range(8):
    r = core.run(50_000)
    print("[ROUND] %d pc=0x%08X %s guard=%s" % (rnd, r["pc"], r["reason"],
          ("0x%08X" % r["guard_at"]) if r["guard_at"] else "-"), flush=True)
    time.sleep(1.5)
mark("F 8 轮跑完")
print("dirty_pages=%d filled=%d devices=%d" % (len(cpu.dirty_pages), len(cpu.filled), len(cpu.router.devices)), flush=True)
