# -*- coding: utf-8 -*-
"""Entry-LR probe: for each watched address, record the first LR (=caller return address)."""
import sys, json
sys.path.insert(0, ".")
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin", "rb").read()
WATCH = {
 0x023001A0:"class-A vfn2 (20x open)", 0x02301D3C:"vfn2", 0x02303D50:"vfn2",
 0x02308FC4:"vfn2", 0x026FEAEC:"ctor+2x open", 0x02518498:"vfn2",
 0x02513A40:"vfn2", 0x02519A04:"vfn2",
 0x02704028:"thunk", 0x02703F98:"submit", 0x02704038:"release", 0x02704044:"test",
 0x02703BA4:"pin orr r1 (body 3BB0)", 0x02703C6C:"pin orr r2 (body 3C78)",
 0x02703D08:"pin bic r3 (body 3D14)", 0x02703C98:"pin tst r2 (no caller)",
 0x02565CB0:"top of dispatch chain", 0x025A573C:"mid", 0x0282CA2C:"mid",
 0x026E8068:"child-dispatch helper", 0x02300048:"ctor loop (vtable 02A77394)",
 0x023004C0:"ctor loop (pin class)",
}
first = {}
counts = {}
cpu = Cpu(img, mode="discovery", with_devices=True)
def mk(addr):
    def cb(uc, address, size, user):
        counts[addr] = counts.get(addr, 0) + 1
        if addr in first: return
        try:
            first[addr] = {"lr": uc.reg_read(UC_ARM_REG_LR), "sp": uc.reg_read(UC_ARM_REG_SP),
                           "r": [uc.reg_read(x) for x in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)]}
        except Exception:
            first[addr] = {"lr": -1, "sp": -1, "r": [0,0,0,0]}
    return cb
for a in WATCH:
    cpu.mu.hook_add(UC_HOOK_CODE, mk(a), begin=a, end=a)
st = cpu.run(max_ins=4000000)
print({k: st[k] for k in ("instructions","pc","stop_reason","wfi") if k in st})
print()
print("%-10s %-30s %-8s %-10s %s" % ("addr","label","hits","lr","r0..r3"))
for a,lab in WATCH.items():
    f = first.get(a)
    if not f:
        print("%08X %-30s %-8s (never entered)" % (a,lab,0)); continue
    print("%08X %-30s %-8d lr=%08X  r0=%08X r1=%08X r2=%08X r3=%08X" %
          (a,lab,counts.get(a,0),f["lr"],*f["r"]))
json.dump({("%08X"%a):{"hits":counts.get(a,0),"lr":first.get(a,{}).get("lr")} for a in WATCH},
          open("_analysis/sa_poll_entrylr.json","w"), indent=1)
