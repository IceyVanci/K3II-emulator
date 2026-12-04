
# -*- coding: utf-8 -*-
"""A-4b：A9 读/写 GPIO 资源时用的对象是谁的、指向哪个寄存器、掩码多少、谁在调用。

0x02703BD0 = 读位（低有效）  0x02703BEC = 读位（高有效）
0x02703B78 = 清位           0x02703BA4 = 置位         (都作用于 [obj+0x10] 与 [obj+0x24])
0x02703C40 = 清位(obj+0x14)  ...
入参：r0 = 资源对象；返回地址在 lr。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_R1)
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
CPU, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = CPU.mu
r32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
HELP = {0x02703BD0: "读-低有效", 0x02703BEC: "读-高有效",
        0x02703B78: "清位", 0x02703BA4: "置位", 0x02703B3C: "写电平"}
seen = {}
def hook(u, address, size, user):
    name = HELP.get(address)
    if name is None: return
    obj = u.reg_read(UC_ARM_REG_R0)
    lr = u.reg_read(UC_ARM_REG_LR)
    try:
        p10 = r32(obj + 0x10); m24 = r32(obj + 0x24); val = r32(p10)
    except Exception:
        p10 = m24 = val = None
    key = (name, obj, p10, m24)
    if key not in seen:
        seen[key] = {"n": 0, "callers": collections.Counter(), "val": val}
    seen[key]["n"] += 1
    if len(seen[key]["callers"]) < 8:
        seen[key]["callers"][lr - 4] += 1
uc.hook_add(UC_HOOK_CODE, hook)
cpu_start = CPU.ins
CPU._stop_reason = ""
pc0 = uc.reg_read(UC_ARM_REG_PC)
r = CPU.run(entry=pc0, max_ins=CPU.ins + 2_000_000)
print("跑完 stop=%s ins=%d" % (r.get("stop_reason"), CPU.ins))
print()
for (name, obj, p10, m24), d in sorted(seen.items(), key=lambda kv: -kv[1]["n"]):
    print("%-8s obj=0x%08X 寄存器=%s 掩码=%s 值=%s  次数=%d"
          % (name, obj,
             ("0x%08X" % p10) if p10 is not None else "--",
             ("0x%08X" % m24) if m24 is not None else "--",
             ("0x%08X" % d["val"]) if d["val"] is not None else "--", d["n"]))
    print("         调用者: %s" % " ".join("0x%08X" % c for c in sorted(d["callers"])))
