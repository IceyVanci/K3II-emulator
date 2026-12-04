
# -*- coding: utf-8 -*-
"""A-6：快门任务（槽 77）等在句柄 128 上；IRQ 0xB0 驱动会给该对象置 bit2。
用内核事件 API 正规地置位，看它能不能被唤醒并走到 S2 读点。

链：TCB77 +0x4C = 0x40A027E8 = 句柄 128；0xB0 驱动把该对象 +0x1C 由 0 变 0x4。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
from k3ii.host.keypad import KeyPad
from k3ii.host.probe import GuestCall

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
TCB_TABLE, TCB_STRIDE = 0x409F8008, 0xF0
THIS = 0x40C08078; SLOT = 77; H_OBJ = 128
POLL = {0x025607CC: "读S2(1)", 0x0256083C: "读S2(2)", 0x025607D4: "置D1"}

def trial(s2_low, do_irq, do_post, budget=400_000):
    cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
    uc = cpu.mu
    pad = KeyPad(cpu); gc = GuestCall(cpu)
    r8  = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    r32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    pad.set_level(0xD0002054, 0x02, 0 if s2_low else 1)
    hits = collections.Counter()
    def hook(u, address, size, user):
        if address in POLL: hits[POLL[address]] += 1
    h = uc.hook_add(UC_HOOK_CODE, hook)
    log = []
    if do_irq:
        cpu._stop_reason = ""
        cpu.irqs_raised += 1; cpu._ic_pending(0xB0)
        cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 20_000)
        log.append("注入0xB0后 位图=0x%08X 槽77=%d" % (r32(0x40A01808+127*0x20+0x1C), r8(TCB_TABLE+SLOT*TCB_STRIDE+0x3B)))
    if do_post:
        ok = gc.post_event(H_OBJ, 0x4)
        log.append("post_event(128,0x4)=%s 位图=0x%08X 槽77=%d"
                   % (ok, r32(0x40A01808+127*0x20+0x1C), r8(TCB_TABLE+SLOT*TCB_STRIDE+0x3B)))
    cpu._stop_reason = ""
    r = cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + budget)
    uc.hook_del(h)
    return {"log": log, "hits": dict(hits), "D1": r8(THIS+0xD1), "E1": r8(THIS+0xE1),
            "state": r8(TCB_TABLE+SLOT*TCB_STRIDE+0x3B), "stop": r.get("stop_reason"),
            "ins": cpu.ins, "wobj": r32(TCB_TABLE+SLOT*TCB_STRIDE+0x4C)}

cases = [("全都不做", False, False, False),
         ("只 post_event", True, False, True),
         ("注入0xB0 + post_event", True, True, True),
         ("注入0xB0 单独", True, True, False)]
for label, low, irq, post in cases:
    d = trial(low, irq, post)
    print("%-22s %s" % (label, " | ".join(d["log"]) if d["log"] else "(无动作)"))
    print("   命中: %-40s D1=%d E1=%d 槽77=%d 等待对象=0x%08X stop=%s"
          % (d["hits"] or "无", d["D1"], d["E1"], d["state"], d["wobj"], d["stop"]))
    print()
