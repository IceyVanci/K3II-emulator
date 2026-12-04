# -*- coding: utf-8 -*-
"""s1_dyn5: census of all GpioPin object accesses (who, which reg, which mask) during boot.

GpioPin layout (measured from 0x02703B40..0x02703C40):
   +0x10 : pointer to the register word  (the *input/data* reg used by the bit ops)
   +0x24 : bit mask
   methods: 0x02703B40 set2(level) 0x02703B78 clear() 0x02703BA4 set()
            0x02703BD0 readBitInv() 0x02703BEC readBit() 0x02703C04 set3(level)
"""
import sys, collections
sys.path.insert(0, ".")
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_R0,
                               UC_ARM_REG_R1, UC_ARM_REG_R4)
from k3ii.engine.cpu import Cpu

IMG = open("_analysis/p0_image.bin", "rb").read()
MAX_INS = int(sys.argv[1]) if len(sys.argv) > 1 else 20_000_000

METH = {
    0x02703B40: "set2",
    0x02703B78: "clear",
    0x02703BA4: "set",
    0x02703BD0: "readBitInv",
    0x02703BEC: "readBit",
    0x02703C04: "set3",
}
c = Cpu(IMG, mode="strict", with_devices=True)
c.timer_enable = True
stat = collections.Counter()           # (method, lr, regaddr, mask) -> n
pinobj = collections.Counter()         # obj -> n

def hook(uc, address, size, user):
    name = METH.get(address)
    if name is None: return
    obj = uc.reg_read(UC_ARM_REG_R0)
    lr = uc.reg_read(UC_ARM_REG_LR)
    try:
        regptr = int.from_bytes(bytes(uc.mem_read(obj + 0x10, 4)), "little")
        mask = int.from_bytes(bytes(uc.mem_read(obj + 0x24, 4)), "little")
        regaddr = int.from_bytes(bytes(uc.mem_read(regptr, 4)), "little") if False else None
    except Exception:
        regptr = -1; mask = 0
    # regaddr: the *address* stored at +0x10 (i.e. the MMIO address the op touches)
    try:
        regaddr = regptr
    except Exception:
        regaddr = -1
    stat[(name, lr, regaddr, mask)] += 1
    pinobj[obj] += 1

c.mu.hook_add(UC_HOOK_CODE, hook, None, 0x02703B00, 0x02703C40)
st = c.run(max_ins=MAX_INS)
print("stop:", st.get("stop_reason"), "ins:", c.ins)
print("--- pin object instances seen: %d ---" % len(pinobj))
print("--- top (method, lr, regaddr, mask) ---")
for k, n in stat.most_common(60):
    nm, lr, reg, mask = k
    print("  %-10s lr=0x%08X reg=0x%08X mask=0x%08X  x%d" % (nm, lr, reg, mask, n))
print("--- by method ---")
agg = collections.Counter()
for (nm, lr, reg, mask), n in stat.items():
    agg[nm] += n
for nm, n in agg.most_common():
    print("   %-10s %d" % (nm, n))
