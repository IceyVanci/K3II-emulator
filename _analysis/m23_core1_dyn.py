# -*- coding: utf-8 -*-
"""m23_core1_dyn.py - L1-b 动态侦查：P-cold 跑一遍，抓
   (1) 是否执行到 0x022EC3BC / 0x022EC3A4 / 0x022E813C / 0x02000434 / 0x02020100
   (2) 对 0xC0001FFC 的实际写入（内存写钩子，SRAM 不是设备，Router 不记）
   (3) 0x02122A08 位设置 API 的调用次数、调用者 LR、写入 (寄存器, 位)
   (4) Router.log 全量设备写，复核"没有把代码地址写进寄存器"
不改镜像、不改模型。输出 -> _analysis/m23_core1_dyn.txt + .json
"""
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                               UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                               UC_ARM_REG_IP)
import unicorn

import profiles
from profiles import IMAGE, RESET_ENTRY

OUT = os.path.join(HERE, "m23_core1_dyn.txt")
lines = []
def W(s=""):
    lines.append(s)
    print(s)

PROFILE = sys.argv[1] if len(sys.argv) > 1 else "P-cold"
TARGET = int(sys.argv[2]) if len(sys.argv) > 2 else profiles.PROFILES[PROFILE]["ins"]

cpu, prof = profiles.build(PROFILE)
mu = cpu.mu

# ---------------- 观测点 ----------------
RANGES = [
    ("writer 0x022EC3A4..0x022EC480（含 store 0x022EC3BC 与 WFI 0x022EC460）", 0x022EC3A4, 0x022EC480),
    ("caller-of-writer 0x022E813C 邻域", 0x022E8120, 0x022E8160),
    ("MIDR 不等分支 0x02000400..0x02000460（含 ldr =0x02020100; bx）", 0x02000400, 0x02000460),
    ("第二核入口 0x02020100..0x02020200", 0x02020100, 0x02020200),
    ("0xC0001FF8 写点 0x020B5290..0x020B52C0", 0x020B5290, 0x020B52C0),
    ("位移位 API 0x02122A08..0x02122A50", 0x02122A08, 0x02122A50),
]
hits = {name: {"count": 0, "first": [], "set_lr": set()} for name, a, b in RANGES}
HIT_CAP = 64

def mk_cb(name):
    def cb(uc, address, size, user):
        d = hits[name]
        d["count"] += 1
        if len(d["first"]) < HIT_CAP:
            d["first"].append(address)
            try:
                d["set_lr"].add(uc.reg_read(UC_ARM_REG_LR))
            except Exception:
                pass
    return cb

for name, a, b in RANGES:
    mu.hook_add(unicorn.UC_HOOK_CODE, mk_cb(name), begin=a, end=b - 4)

# 0xC0001FFC 实际的 store（SRAM，不经 Router）
srchits = []

def on_sram_write(uc, access, address, size, value, user):
    if 0xC0001FF0 <= address <= 0xC0002000:
        try:
            regs = [uc.reg_read(r) for r in (UC_ARM_REG_PC, UC_ARM_REG_R0,
                                             UC_ARM_REG_R1, UC_ARM_REG_R2,
                                             UC_ARM_REG_R3)]
        except Exception:
            regs = [0] * 5
        srchits.append({"pc": regs[0], "addr": address, "size": size,
                        "value": (value if value is not None else None),
                        "r0": regs[1], "r1": regs[2], "r2": regs[3], "r3": regs[4],
                        "ins": cpu.ins})
mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, on_sram_write, begin=0xC0001FF0, end=0xC0001FFF)

# 位设置 API 每次调用时抓 r3(基址) 与 r2(掩码)——store 点已由 Router 记 addr/value
bitapi = []

def on_bitapi(uc, access, address, size, value, user):
    pass

# ---------------- 跑 ----------------
target = cpu.ins + TARGET
entry = RESET_ENTRY
cpu._stop_reason = ""
guard = 0
while cpu.ins < target:
    guard += 1
    if guard > 64:
        cpu._stop_reason = cpu._stop_reason or "guard"
        break
    cpu._stop_reason = ""
    cpu.run(entry=entry, max_ins=target)
    entry = mu.reg_read(UC_ARM_REG_PC)
    if cpu._stop_reason in ("uc-error", "strict-unknown-access", "strict-noexec",
                            "max-instructions", "guard"):
        break
    if cpu._stop_reason == "idle-wfi":
        break
    if cpu.timer_enable is False and cpu._stop_reason:
        break

W("=" * 78)
W("动态运行：profile=%s  目标=%d 条指令" % (PROFILE, TARGET))
W("=" * 78)
W("实跑到              ins = %d" % cpu.ins)
W("停止原因            = %s" % (cpu._stop_reason or "max-instructions"))
W("设备写总数 Router   = %d（Router.log 记录 %d 条）" % (cpu.router.writes, len(cpu.router.log)))
W("")

W("-- 关键代码点是否被执行 --")
for name, a, b in RANGES:
    d = hits[name]
    lrs = sorted(d["set_lr"])
    W("   %-62s 命中=%d 次  LR集合=%s" % (
        name, d["count"],
        " ".join("0x%08X" % x for x in lrs[:8]) if lrs else "-"))
    if d["first"]:
        uniq = []
        for x in d["first"]:
            if x not in uniq:
                uniq.append(x)
        W("        首次执行到的地址（去重，前 12 个）: %s" % " ".join("0x%08X" % x for x in uniq[:12]))
W("")

W("-- 0xC0001FF0..0xC0001FFF 的实际内存写（SRAM，不经 Router）共 %d 次 --" % len(srchits))
for h in srchits[:40]:
    W("   pc=0x%08X 写 0x%08X 值=%s size=%d r0=%s r1=%s r2=%s r3=%s" % (
        h["pc"], h["addr"],
        ("0x%08X" % h["value"]) if h["value"] is not None else "未知",
        h["size"], *[("0x%08X" % h[k]) for k in ("r0", "r1", "r2", "r3")]))
if not srchits:
    W("   （一次都没有）")
W("")

# ---------------- Q2：位设置 API 的反解 ----------------
W("=" * 78)
W("Q2 位设置 API（store pc=0x02122A44）的写点反解")
W("=" * 78)
LOG = list(cpu.router.log)
W("Router.log 总条数 = %d" % len(LOG))
from collections import Counter, OrderedDict
pc_count = Counter(e[0] for e in LOG)
W("写点 PC 频次 top15: %s" % [(hex(p), c) for p, c in pc_count.most_common(15)])
W("")

def decode_bit(addr, value):
    """已知 API 形态：addr = 0xF8101000 + 0x100 + 4*(n>>5) ; value = 1<<(n&31)"""
    off = addr - 0xF8101000
    base = off - 0x100
    if base < 0 or base % 4:
        return None
    word = base // 4
    if value is None or value == 0 or (value & (value - 1)) != 0:
        bit = None
    else:
        bit = value.bit_length() - 1
    return word, bit, (None if bit is None else word * 32 + bit)

bit_writes = [e for e in LOG if e[0] == 0x02122A44]
W("pc=0x02122A44 的写共 %d 次" % len(bit_writes))
rows = []
for (pc, addr, value, size) in bit_writes:
    d = decode_bit(addr, value)
    rows.append((addr, value, size, d))
    W("   写 0x%08X 值=0x%08X size=%d -> 字#%s 位#%s n=%s" % (
        addr, value, size,
        d[0] if d else "?", d[1] if d else "?", d[2] if d else "?"))
W("")

# 同类 API 的邻近写点（同一函数里其它 str）
near = [e for e in LOG if 0x02122A00 <= e[0] <= 0x02122A50 and e[0] != 0x02122A44]
W("同一 API 函数内其它写点（pc 0x02122A00..0x02122A50）共 %d 次:" % len(near))
for (pc, addr, value, size) in near[:40]:
    W("   pc=0x%08X 写 0x%08X 值=0x%08X size=%d" % (pc, addr, value, size))
W("")

# n 清单
ns = sorted({d[2] for _, _, _, d in rows if d and d[2] is not None})
W("被置位的 n 清单（升序）: %s" % ns)
W("n 的个数 = %d，被置位次数合计 = %d" % (len(ns), len(rows)))
words = sorted({d[0] for _, _, _, d in rows if d and d[0] is not None})
W("涉及的 32 位字下标: %s" % words)
W("")

# ---------------- 复核：设备写里有没有"代码地址" ----------------
IMG_LO, IMG_HI = 0x02000000, 0x0300F000
code_addrs = [(pc, addr, value, size) for (pc, addr, value, size) in LOG
              if IMG_LO <= (value or 0) < IMG_HI]
W("=" * 78)
W("复核 m22 结论：1247 次设备写里，值落在镜像/代码段 [0x02000000,0x0300F000) 的共 %d 条" % len(code_addrs))
for t in code_addrs:
    W("   pc=0x%08X 写 0x%08X 值=0x%08X size=%d" % t)
W("")
W("另：值落在 TCM [0x00000000,0x00200000) 的写共 %d 条" % len(
    [e for e in LOG if 0x0 <= (e[2] or 0) < 0x00200000]))
for t in [e for e in LOG if 0x0 <= (e[2] or 0) < 0x00200000][:20]:
    W("   pc=0x%08X 写 0x%08X 值=0x%08X size=%d" % t)
W("")

dev_hist = OrderedDict()
for (pc, addr, value, size) in LOG:
    dev_hist.setdefault(addr, 0)
    dev_hist[addr] += 1
W("设备写覆盖的不同地址数 = %d" % len(dev_hist))
W("按地址（前 40 个）：")
for a in list(dev_hist)[:40]:
    W("   0x%08X x%d" % (a, dev_hist[a]))
W("")

json.dump({
    "profile": PROFILE, "target_ins": TARGET, "ins": cpu.ins,
    "stop_reason": cpu._stop_reason or "max-instructions",
    "router_writes": cpu.router.writes,
    "router_log_len": len(LOG),
    "range_hits": {name: {"count": hits[name]["count"],
                          "lrs": sorted(hits[name]["set_lr"]),
                          "first": hits[name]["first"]} for name, a, b in RANGES},
    "sram_writes_1FF0": srchits,
    "bit_api_writes": [[a, v, s, d] for a, v, s, d in rows],
    "bit_api_other": near,
    "n_list": ns,
    "log": LOG,
}, open(os.path.join(HERE, "m23_core1_dyn.json"), "w", encoding="utf-8"),
    ensure_ascii=False, indent=1)

open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
