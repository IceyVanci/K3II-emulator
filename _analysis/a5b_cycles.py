
# -*- coding: utf-8 -*-
"""A-5b：反复唤醒快门任务（槽 77），看它能不能走到 S2 读取点 0x025607CC，并在按下时置标志。"""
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
THIS = 0x40C08078; SLOT = 77
POLL_PCS = {0x025607CC: "读S2(第一处)", 0x0256083C: "读S2(第二处)", 0x025607D4: "置D1"}

def trial(s2_low, cycles=300):
    cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
    uc = cpu.mu
    pad = KeyPad(cpu)
    r8 = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    pad.set_level(0xD0002054, 0x02, 0 if s2_low else 1)
    gc = GuestCall(cpu)
    hits = collections.Counter()
    def hook(u, address, size, user):
        if address in POLL_PCS:
            hits[POLL_PCS[address]] += 1
    h = uc.hook_add(UC_HOOK_CODE, hook)
    d1_hist = []
    for i in range(cycles):
        gc.wake_task(SLOT)
        cpu._stop_reason = ""
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_PC))
        cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 30_000)
        v = r8(THIS + 0xD1)
        if not d1_hist or d1_hist[-1] != v:
            d1_hist.append(v)
        if hits.get("置D1"):
            break
    uc.hook_del(h)
    return cpu, hits, d1_hist, r8(TCB_TABLE+SLOT*TCB_STRIDE+0x3B)

for label, low in (("S2 高（未按）", False), ("S2 拉低（按下）", True)):
    cpu, hits, hist, st = trial(low)
    print("%-16s 命中: %s" % (label, dict(hits) or "无"))
    print("                 D1 历史: %s  槽77 状态=%d ins=%d"
          % (hist, st, cpu.ins))
    print()
