
# -*- coding: utf-8 -*-
"""E-4：唤醒返回值对了，任务会不会继续走？

实测内核 block 0x0213F3D8：等的对象存 TCB+0x4C，返回值槽在 [TCB+0x50]，
未满足时写 0xFFCC0000，已满足时写 0xFFCE0000。
之前我们用 make_ready(TCB, 0) 唤醒 —— 返回码 0 既不是成功也不是失败，
任务起来 84 条就又回去了。这次改成传 0xFFCE0000（成功）。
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
TB, ST = 0x409F8008, 0xF0
SLOT, THIS = 77, 0x40C08078
OBJ128 = 0x40A01808 + 127*0x20

def trial(retcode, pressed, cycles=8):
    cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
    uc = cpu.mu
    r8 = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    r32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    pad = KeyPad(cpu)
    pad.set_level(0xD0002054, 0x02, 0 if pressed else 1)
    gc = GuestCall(cpu)
    trace = collections.Counter()
    def hook(u, address, size, user):
        trace[address] += 1
    h = uc.hook_add(UC_HOOK_CODE, hook)
    total = 0
    for i in range(cycles):
        cpu._stop_reason = ""
        gc.call(0x0213F068, [gc.tcb(SLOT), retcode], 300_000, restore_sp=0x409F7FF8)
        cpu._stop_reason = ""
        before = cpu.ins
        cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 60_000)
        total += cpu.ins - before
    uc.hook_del(h)
    return {"ins": total, "state": r8(TB+SLOT*ST+0x3B), "D1": r8(THIS+0xD1),
            "reads": trace.get(0x0256083C, 0), "branch": trace.get(0x02560858, 0),
            "bytes": r32(OBJ128+0x1C)}

for label, rcode, pressed in (
        ("返回码 0        + 未按", 0, False),
        ("返回码 0xCE0000 + 未按", 0xFFCE0000, False),
        ("返回码 0xCE0000 + 按下", 0xFFCE0000, True),
        ("返回码 0xCE0000 + 按下 x16", 0xFFCE0000, True)):
    cycles = 16 if "x16" in label else 8
    d = trial(rcode, pressed, cycles)
    print("%-26s 执行 %6d 条  槽77 状态=%d  S2读=%d 发事件分支=%d  D1=%d  位图=0x%02X"
          % (label, d["ins"], d["state"], d["reads"], d["branch"], d["D1"], d["bytes"]))
