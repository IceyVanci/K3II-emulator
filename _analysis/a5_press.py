
# -*- coding: utf-8 -*-
"""A-5：把 S2 拉低（按下），唤醒快门任务（TCB 槽 77），看它的内部标志会不会变。

依据（全部实测）：
  * 0x025607CC/0x0256083C bl 0x02703BD0（低有效读位），对象 [r4+0x3C] = 0x40B202A8，
    它的 +0x10 = 0xD0002054、+0x24 = 0x00000002  -> 就是 S2，低电平 = 按下
  * 按下时 0x025607D4 strbne r7,[r4,#0xD1]
  * TCB 槽 77 的 arg = 0x40C08078，main = 0x02560864（= sub r0,r0,#8; bl 0x0255FF30）
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
from k3ii.host.keypad import KeyPad
from k3ii.host.probe import GuestCall

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
TCB_TABLE, TCB_STRIDE = 0x409F8008, 0xF0
THIS = 0x40C08078
SLOT = 77

def trial(s2_low, wake, budget=200_000):
    cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
    uc = cpu.mu
    pad = KeyPad(cpu)
    r32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    r8  = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    # 读低有效：引脚为 0 才是「按下」。所以按下 = 把该位清 0。
    pad.set_level(0xD0002054, 0x02, 0 if s2_low else 1)
    before = {"flag_d1": r8(THIS+0xD1), "flag_e1": r8(THIS+0xE1),
              "state77": r8(TCB_TABLE+SLOT*TCB_STRIDE+0x3B), "ins": cpu.ins}
    woke = False
    if wake:
        gc = GuestCall(cpu)
        woke = gc.wake_task(SLOT)
        before["state_after_wake"] = r8(TCB_TABLE+SLOT*TCB_STRIDE+0x3B)
    cpu._stop_reason = ""
    pc = uc.reg_read(UC_ARM_REG_PC)
    r = cpu.run(entry=pc, max_ins=cpu.ins + budget)
    after = {"flag_d1": r8(THIS+0xD1), "flag_e1": r8(THIS+0xE1),
             "state77": r8(TCB_TABLE+SLOT*TCB_STRIDE+0x3B), "ins": cpu.ins}
    return cpu, before, after, woke, r.get("stop_reason")

for label, low, wake in (("基线（S2 高 + 不唤醒）", False, False),
                         ("S2 拉低 + 不唤醒", True, False),
                         ("S2 拉低 + 唤醒槽77", True, True),
                         ("S2 高   + 唤醒槽77", False, True)):
    cpu, b, a, woke, stop = trial(low, wake)
    print("%-22s 唤醒原语=%s" % (label, woke))
    print("   前: state77=%d D1=%d E1=%d ins=%d"
          % (b["state77"], b["flag_d1"], b["flag_e1"], b["ins"]))
    if "state_after_wake" in b:
        print("   wake_task 之后 state77=%d" % b["state_after_wake"])
    print("   后: state77=%d D1=%d E1=%d ins=%d stop=%s"
          % (a["state77"], a["flag_d1"], a["flag_e1"], a["ins"], stop))
    print("   变化: D1 %d->%d  E1 %d->%d  任务状态 %d->%d"
          % (b["flag_d1"], a["flag_d1"], b["flag_e1"], a["flag_e1"], b["state77"], a["state77"]))
    print()
