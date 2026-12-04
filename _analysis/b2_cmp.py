
# -*- coding: utf-8 -*-
"""对比：A9 先跑 / 不先跑，C-Core 的第一次 emu_start 结果差异 + 错误文本。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
from k3ii.engine.dualcore import SecondCore
IMG = os.path.join(here, "p0_image.bin")
CK = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
img = open(IMG, "rb").read()

for variant in ("不先跑 A9", "先跑 A9 5 万条"):
    cpu, _ = S.restore(img, S.read(CK), mode="strict", with_devices=True)
    uc = cpu.mu
    print("=== %s | restore 后 stop_reason=%r track=%s ===" % (variant, cpu._stop_reason, cpu.pages_tracked))
    if variant.startswith("先跑"):
        cpu._stop_reason = ""
        cpu.run(max_ins=cpu.ins + 50_000)
        print("    A9 跑完 stop=%r ins=%d 0xC0001FFC=0x%08X"
              % (cpu._stop_reason, cpu.ins, int.from_bytes(bytes(uc.mem_read(0xC0001FFC,4)),"little")))
    core = SecondCore(cpu, entry=0x02020100, sp=0xC0008000, cpsr=0x13 | 0xC0)
    r = core.run(50_000)
    print("    C-Core 轮0 pc=0x%08X reason=%s err=%s" % (r["pc"], r["reason"], (r["error"] or "")[:100]))
    print("    C-Core 内部寄存器: cpsr=0x%08X sp=0x%08X lr=0x%08X" % (core.cpsr, core.regs[13], core.regs[14]))
    r = core.run(50_000)
    print("    C-Core 轮1 pc=0x%08X reason=%s err=%s" % (r["pc"], r["reason"], (r["error"] or "")[:100]))
    core.close()
    print()
