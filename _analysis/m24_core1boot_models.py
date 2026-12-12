# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import unicorn
from unicorn import Uc
from unicorn.arm_const import *
print("== unicorn ARM cpu model 常量 ==")
names = [n for n in dir(unicorn.arm_const) if n.startswith("UC_CPU_ARM")]
print("  count:", len(names))
for n in names:
    print("   ", n, hex(getattr(unicorn.arm_const, n)))
print()
CODE = 0
LOOP = (0xEAFFFFFE).to_bytes(4, "little")
MIDR_CODE = bytes.fromhex("100f10ee") + LOOP
for name in ("UC_CPU_ARM_ARM1176", "UC_CPU_ARM_ARM926", "UC_CPU_ARM_ARM1136_R2",
             "UC_CPU_ARM_CORTEX_A9", "UC_CPU_ARM_CORTEX_A15", "UC_CPU_ARM_ARM11MPCORE"):
    if not hasattr(unicorn.arm_const, name):
        print("%-24s 不存在" % name); continue
    uid = getattr(unicorn.arm_const, name)
    uc = Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
    # 先 mem_map 再设模型（模拟 SecondCore 的构造顺序）
    uc.mem_map(0x10000000, 0x1000)
    ok = "ok"
    try:
        uc.ctl_set_cpu_model(uid)
    except Exception as exc:
        ok = "FAIL: " + str(exc)[:50]
    uc.mem_write(0x10000000, MIDR_CODE)
    uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
    got = {}
    def h(u, addr, size, user):
        if addr == 0x10000004 and "v" not in got:
            got["v"] = u.reg_read(UC_ARM_REG_R0)
    uc.hook_add(unicorn.UC_HOOK_CODE, h)
    err = None
    try:
        uc.emu_start(0x10000000, 0, count=2)
    except Exception as exc:
        err = str(exc)[:60]
    v = got.get("v")
    print("%-24s set=%-22s MIDR=%s  part=0x%03X  %s  err=%s" % (
        name, ok, ("0x%08X" % v) if v is not None else "None",
        ((v >> 4) & 0xFFF) if v is not None else 0,
        ("NOT-A9" if v is not None and (v & 0xFFF0) != 0xC090 else "A9!"), err))
