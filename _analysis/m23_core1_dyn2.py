# -*- coding: utf-8 -*-
"""m23_core1_dyn2.py - 补测：0xFFFFA040 家族、交班等待循环、第二核入口是否被执行；
以及 Router.reads 里 0xF8101100 位图区被读了多少次。
输出 -> _analysis/m23_core1_dyn2.txt
"""
import json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0
import unicorn
import profiles
from profiles import RESET_ENTRY

lines = []
def W(s=""):
    lines.append(s); print(s)

cpu, prof = profiles.build("P-cold")
mu = cpu.mu
RANGES = [
    ("0xFFFFA040 家族 0x020084F0..0x020085A0", 0x020084F0, 0x020085A0),
    ("0xFFFFA040 家族 0x02152EB0..0x02152EF0", 0x02152EB0, 0x02152EF0),
    ("交班等待 0x02000418..0x02000440", 0x02000418, 0x02000440),
    ("第二核入口 0x02020100..0x02020124", 0x02020100, 0x02020124),
    ("0xC0001FF8 双写 0x020B529C..0x020B52C4", 0x020B529C, 0x020B52C4),
    ("交班写函数 0x022EC3A4..0x022EC460", 0x022EC3A4, 0x022EC460),
]
hits = {n: {"c": 0, "lrs": set(), "first": []} for n, a, b in RANGES}
def mk(n):
    def cb(uc, address, size, user):
        d = hits[n]; d["c"] += 1
        if len(d["first"]) < 40:
            d["first"].append(address)
            try: d["lrs"].add(uc.reg_read(UC_ARM_REG_LR))
            except Exception: pass
    return cb
for n, a, b in RANGES:
    mu.hook_add(unicorn.UC_HOOK_CODE, mk(n), begin=a, end=b-4)

srchits = []
def on_w(uc, access, address, size, value, user):
    if 0xC0001FF0 <= address <= 0xC0001FFF:
        srchits.append({"ins": cpu.ins, "pc": uc.reg_read(UC_ARM_REG_PC),
                        "addr": address, "value": value, "size": size})
mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, on_w, begin=0xC0001FF0, end=0xC0001FFF)
mpc = []
def on_mp(uc, access, address, size, value, user):
    mpc.append({"ins": cpu.ins, "pc": uc.reg_read(UC_ARM_REG_PC),
                "addr": address, "value": value, "size": size})
mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, on_mp, begin=0xFFFF0000, end=0xFFFFFFFF)

target = cpu.ins + profiles.PROFILES["P-cold"]["ins"]
entry = RESET_ENTRY; cpu._stop_reason = ""; guard = 0
while cpu.ins < target:
    guard += 1
    if guard > 64: cpu._stop_reason = cpu._stop_reason or "guard"; break
    cpu._stop_reason = ""
    cpu.run(entry=entry, max_ins=target)
    entry = mu.reg_read(UC_ARM_REG_PC)
    if cpu._stop_reason in ("uc-error","strict-unknown-access","strict-noexec","max-instructions","guard"): break
    if cpu._stop_reason == "idle-wfi": break
    if cpu.timer_enable is False and cpu._stop_reason: break

W("ins=%d stop=%s" % (cpu.ins, cpu._stop_reason or "max-instructions"))
W("")
for n, a, b in RANGES:
    d = hits[n]
    W("%-46s 命中=%d 次  LR=%s" % (n, d["c"],
        " ".join("0x%08X" % x for x in sorted(d["lrs"])[:6]) if d["lrs"] else "-"))
    if d["first"]:
        u = []
        for x in d["first"]:
            if x not in u: u.append(x)
        W("      执行到的地址: %s" % " ".join("0x%08X" % x for x in u[:14]))
W("")
W("-- 0xC0001FF0..0xC0001FFF 的写（带指令序号）--")
for h in srchits:
    W("   ins=%-9d pc=0x%08X -> 0x%08X 值=0x%08X size=%d" % (
        h["ins"], h["pc"], h["addr"], h["value"] or 0, h["size"]))
if not srchits: W("   （无）")
W("")
W("-- 0xFFFF0000..0xFFFFFFFF（MPCore 私有区）的写 --")
for h in mpc:
    W("   ins=%-9d pc=0x%08X -> 0x%08X 值=0x%08X" % (h["ins"], h["pc"], h["addr"], h["value"] or 0))
if not mpc: W("   （无）")
W("")

rc = cpu.router.reads
def sumr(lo, hi):
    return sum(c for a, c in rc.items() if lo <= a < hi)
W("-- Router.reads 统计（读次数）--")
W("   0xF8101000..0xF8101FFF（0x100x 位图区）读次数 = %d" % sumr(0xF8101000, 0xF8102000))
W("   0xF8101100..0xF8101120（前 8 个位图字）读次数 = %d" % sumr(0xF8101100, 0xF8101120))
W("   0xFFFF0000..0xFFFFFFFF 读次数 = %d" % sumr(0xFFFF0000, 0x100000000))
W("   0xFFFFA040 读次数 = %d" % rc.get(0xFFFFA040, 0))
W("   0xC0001FFC 不在 Router（SRAM 非设备），由内存写钩子直接观测")
W("")
W("-- 0xF8101100..0xF8101120 逐地址读次数 --")
for a in range(0xF8101100, 0xF8101120, 4):
    W("   0x%08X : %d" % (a, rc.get(a, 0)))
json.dump({"ins": cpu.ins, "stop": cpu._stop_reason or "max-instructions",
           "hits": {n: {"c": hits[n]["c"], "lrs": sorted(hits[n]["lrs"]),
                        "first": hits[n]["first"]} for n, a, b in RANGES},
           "srchits": srchits, "mpc": mpc,
           "reads_bitmap": sumr(0xF8101000, 0xF8102000)},
          open(os.path.join(HERE, "m23_core1_dyn2.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
open(os.path.join(HERE, "m23_core1_dyn2.txt"), "w", encoding="utf-8").write("\n".join(lines)+"\n")
print("[written] m23_core1_dyn2.txt")
