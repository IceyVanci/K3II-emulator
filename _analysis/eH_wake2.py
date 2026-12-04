
# -*- coding: utf-8 -*-
"""E-15：VFP 跳过生效之后，任务切换能不能走完？

判据：
  1) vfp_skips 会不会 >0（= 固件真的把 FPU 打开了，并且切换时保存/恢复 VFP）；
  2) 任务体 0x0255FF30 会不会被执行；
  3) 槽 77 的状态变化。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_FPEXC
from k3ii.engine import snapshot as S
from k3ii.host.probe import GuestCall

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
TB, ST = 0x409F8008, 0xF0
SLOT = 77
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
r8 = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")
r32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
T = TB + SLOT*ST
print("FPEXC = 0x%08X (EN=%d)" % (uc.reg_read(UC_ARM_REG_FPEXC), (uc.reg_read(UC_ARM_REG_FPEXC)>>30)&1))
hits = collections.Counter()
def hook(u, address, size, user):
    if address in (0x0255FF30, 0x0256083C, 0x02560858, 0x0213D20C):
        hits[address] += 1
h = uc.hook_add(UC_HOOK_CODE, hook)
gc = GuestCall(cpu)
cpu._stop_reason = ""
gc.call(0x0213F068, [T, 0xFFCE0000], 300_000, restore_sp=0x409F7FF8)
print("make-ready 之后: 槽77 状态=%d FPEXC=0x%08X vfp_skips=%d"
      % (r8(T+0x3B), uc.reg_read(UC_ARM_REG_FPEXC), cpu.vfp_skips))
for k in range(10):
    cpu._stop_reason = ""
    cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 100_000)
    if hits:
        break
uc.hook_del(h)
print("跑了 %d 条: vfp_skips=%d 槽77 状态=%d" % (10*100_000, cpu.vfp_skips, r8(T+0x3B)))
print("命中: 任务体=%d S2读=%d 发事件=%d 切换函数=%d"
      % (hits.get(0x0255FF30, 0), hits.get(0x0256083C, 0),
         hits.get(0x02560858, 0), hits.get(0x0213D20C, 0)))
