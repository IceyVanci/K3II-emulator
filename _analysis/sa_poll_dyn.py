# -*- coding: utf-8 -*-
import sys, time, json
sys.path.insert(0, ".")
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_R0, UC_ARM_REG_R1,
                               UC_ARM_REG_R2, UC_ARM_REG_R3)
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin", "rb").read()
MAXINS = int(sys.argv[1]) if len(sys.argv) > 1 else 4000000
WATCH = {0x02704028: "thunk", 0x02703F98: "submit", 0x02704038: "cancel",
         0x02704044: "test", 0x02704034: "b_to_3F98"}

events = []
cpu = Cpu(img, mode="discovery", with_devices=True)
print("engine built", flush=True)

def mk(addr, tag):
    def cb(uc, address, size, user):
        try:
            lr = uc.reg_read(UC_ARM_REG_LR); sp = uc.reg_read(UC_ARM_REG_SP)
            regs = [uc.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)]
        except Exception:
            lr = sp = 0xFFFFFFFF; regs = [0]*4
        if len(events) < 400:
            events.append({"addr": addr, "tag": tag, "lr": lr, "sp": sp, "r": regs})
    return cb

for a, t in WATCH.items():
    cpu.mu.hook_add(UC_HOOK_CODE, mk(a, t), begin=a, end=a)

t0 = time.time()
st = cpu.run(max_ins=MAXINS)
print("run %.1fs" % (time.time() - t0))
print({k: st[k] for k in ("instructions", "pc", "stop_reason", "wfi", "console_chars") if k in st})
print("watch events:", len(events))
for i, e in enumerate(events[:100]):
    print("%3d  %08X %-12s lr=%08X sp=%08X r0=%08X r1=%08X r2=%08X r3=%08X" %
          (i, e["addr"], e["tag"], e["lr"], e["sp"], *e["r"]))
json.dump(events, open("_analysis/sa_poll_dyn.json", "w"), indent=0)
