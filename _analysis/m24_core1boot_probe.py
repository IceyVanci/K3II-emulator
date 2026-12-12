# -*- coding: utf-8 -*-
"""实验 A：Unicorn 里 mrc p15,0,rX,c0,c0,0（MIDR）到底读出什么。

只读探测：不碰镜像、不碰 k3ii/。产物前缀 m24_core1boot_。
"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import unicorn
from unicorn import Uc, UC_HOOK_CODE, UC_HOOK_MEM_UNMAPPED
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_CPSR

CODE = 0x10000000
LOOP = (0xEAFFFFFE).to_bytes(4, "little")

print("unicorn:", getattr(unicorn, "__version__", "?"))
print()

def run_one(enc_hex, label, count=2):
    uc = Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
    uc.mem_map(CODE, 0x1000)
    uc.mem_write(CODE, bytes.fromhex(enc_hex) + LOOP)
    got = {}
    def h(u, addr, size, user):
        if addr == CODE + 4 and "v" not in got:
            got["v"] = u.reg_read(UC_ARM_REG_R0) & 0xFFFFFFFF
    uc.hook_add(UC_HOOK_CODE, h)
    def hunm(u, access, address, size, value, user):
        got["unmapped"] = address
        return False
    uc.hook_add(UC_HOOK_MEM_UNMAPPED, hunm)
    uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
    err = None
    try:
        uc.emu_start(CODE, 0, count=count)
    except Exception as exc:
        err = str(exc)[:80]
    v = got.get("v")
    print("%-28s enc=%s -> r0=%s  err=%s unmapped=%s"
          % (label, enc_hex, ("0x%08X" % v) if v is not None else "None", err,
             got.get("unmapped")))
    return v

midr = run_one("100f10ee", "mrc p15,0,r0,c0,c0,0")
print()
if midr is not None:
    part = (midr >> 4) & 0xFFF
    print("  MIDR        = 0x%08X" % midr)
    print("  implementer = 0x%02X" % ((midr >> 24) & 0xFF))
    print("  variant     = 0x%X" % ((midr >> 20) & 0xF))
    print("  architecture= 0x%X" % ((midr >> 16) & 0xF))
    print("  part number = 0x%03X" % part)
    print("  revision    = 0x%X" % (midr & 0xF))
    print("  MIDR & 0x0000FFF0 = 0x%08X ; firmware expects 0x0000C090 -> %s"
          % (midr & 0x0000FFF0, "MATCH(A9)" if (midr & 0x0000FFF0) == 0x0000C090 else "NOT MATCH(non-A9)"))
print()
print("-- 其它 p15 读取（旁证：Unicorn 是通用 ARM 还是具体型号）--")
for label, enc in (("c0,c0,0 (MIDR again)", "100f10ee"),
                   ("c0,c0,1 (CTR)",       "101f10ee"),
                   ("c0,c0,2 (TCMTR)",     "102f10ee"),
                   ("c0,c0,3 (TLBTR)",     "103f10ee"),
                   ("c0,c0,4 (MIDR? multi)", "104f10ee"),
                   ("c0,c0,5 (MPIDR)",     "105f10ee"),
                   ("c0,c0,6 (REVIDR)",    "106f10ee")):
    run_one(enc, label)
