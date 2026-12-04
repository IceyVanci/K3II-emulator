
# -*- coding: utf-8 -*-
"""A-4b：A9 读 0xD0002054 用的资源对象是谁的、掩码多少、谁在调用。"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
pc = uc.reg_read(15)
hits = collections.Counter()
def on_intr(u, intno, user):
    pc = u.reg_read(UC_ARM_REG_PC)
    try: w = int.from_bytes(bytes(u.mem_read(pc, 4)), "little")
    except Exception: w = 0
    u.reg_write(UC_ARM_REG_R0, 0); u.reg_write(UC_ARM_REG_PC, pc + 4); return True

from unicorn import UC_HOOK_INTR
uc.hook_add(UC_HOOK_INTR, on_intr)
steps = [0]
def stop_after_2_ticks(cpu_):
    pass
# 直接跑 300 万条，让 GPIO 轮询多发生几次
cpu._stop_reason = ""
r = cpu.run(entry=pc, max_ins=cpu.ins + 3_000_000)
print("跑完 stop=%s ins=%d" % (r.get("stop_reason"), cpu.ins))
