# -*- coding: utf-8 -*-
"""m23_core1_static.py - L1-b 静态侦查：A9 镜像里有没有"把第二核放出来"的动作。

只读镜像，不改、不补丁。输出 -> _analysis/m23_core1_static.txt
"""
import hashlib
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
OUT = os.path.join(HERE, "m23_core1_static.txt")

raw = open(IMG, "rb").read()
N = len(raw)
END = BASE + N
sha = hashlib.sha256(raw).hexdigest().upper()

lines = []
def W(s=""):
    lines.append(s)

def va(off):
    return BASE + off

def off_of(addr):
    return addr - BASE

def rd32(addr):
    o = off_of(addr)
    if 0 <= o <= N - 4:
        return int.from_bytes(raw[o:o + 4], "little")
    return None

W("# m23_core1_static.txt  L1-b 静态侦查（只读镜像）")
W("image       = _analysis/p0_image.bin")
W("size        = %d (0x%X)" % (N, N))
W("sha256      = %s" % sha)
W("base        = 0x%08X .. 0x%08X (exclusive)" % (BASE, END))
W("")

# ---------------------------------------------------------------- §1 魔数与字面量
W("=" * 78)
W("§1 关键字的字节级全镜像扫描")
W("=" * 78)

def scan_bytes(pat):
    hits = []
    start = 0
    while True:
        i = raw.find(pat, start)
        if i < 0:
            break
        hits.append(i)
        start = i + 1
    return hits

def le32(v):
    return v.to_bytes(4, "little")

MAGICS = [
    ("0xA55A5AA5 (LE 小端字节序)", le32(0xA55A5AA5)),
    ("0xA55A5AA5 (BE 大端字节序)", le32(0xA55A5AA5)[::-1]),
    ("0x5AA5A55A (LE)", le32(0x5AA5A55A)),
    ("0x55555555 (LE)", le32(0x55555555)),
    ("0xAAAA5555 (LE)", le32(0xAAAA5555)),
    ("0xFFFFFFFF (LE)", le32(0xFFFFFFFF)),
    ("0xC0001FFC (LE)", le32(0xC0001FFC)),
    ("0xC0001FF8 (LE)", le32(0xC0001FF8)),
    ("0xC0000000 (LE)", le32(0xC0000000)),
]
magic_hits = {}
for name, pat in MAGICS:
    hits = scan_bytes(pat)
    magic_hits[name] = hits
    W("%-28s 次数=%-6d 前12个地址: %s" % (
        name, len(hits),
        " ".join("0x%08X" % va(h) for h in hits[:12])))
W("")

W("-- 0xA55A5AA5 (LE) 全部出现点（VA / 所在4字节对齐 / 是否在疑似代码页）--")
h = magic_hits["0xA55A5AA5 (LE 小端字节序)"]
for i, off in enumerate(h):
    W("   #%-3d 0x%08X (off 0x%06X) align4=%s" % (
        i + 1, va(off), off, "yes" if off % 4 == 0 else "no"))
W("")

# ---------------------------------------------------------------- §2 地址空间覆盖
W("=" * 78)
W("§2 镜像覆盖 vs 第二核可能的代码/数据段")
W("=" * 78)
SEGS = [
    ("0x00000000-0x0000FFFF  ITCM 低 64K（C-Core 向量/跳板）", 0x00000000, 0x00010000),
    ("0x00100000-0x001FFFFF  可疑第二核段（任务书点名）", 0x00100000, 0x00200000),
    ("0x00100000-0x002FFFFF  任务书点名整段", 0x00100000, 0x00300000),
    ("0x01000000-0x010FFFFF  0x0100_xxxx（交班字 0x0100FFF8 所在）", 0x01000000, 0x01100000),
    ("0x02000000-0x0300EFFF  本镜像自身", BASE, END),
    ("0x40000000-0x4000FFFF  DRAM 头（第二核栈 0x40008000 一带）", 0x40000000, 0x40010000),
    ("0xC0000000-0xC000FFFF  SRAM（交班字 0xC0001FFC）", 0xC0000000, 0xC0010000),
    ("0xFFFF0000-0xFFFF0FFF  MPCore 私有外设（SCU/GIC）", 0xFFFF0000, 0xFFFF1000),
]
for name, lo, hi in SEGS:
    overlap = min(hi, END) - max(lo, BASE)
    inside = overlap > 0
    W("%-52s 覆盖=%s%s" % (name, "YES" if inside else "NO",
                            (" (%d B)" % overlap) if inside else " (镜像不含任何字节)"))
W("")
W("镜像末地址 = 0x%08X；任务书点名的 0x00100000-0x00300000 与镜像 [0x%08X,0x%08X) 无交集。" % (END - 1, BASE, END))
W("")

# ---------------------------------------------------------------- §3 全镜像 ARM 线性扫描
W("=" * 78)
W("§3 全镜像 ARM 线性扫描（capstone 5.0.7，skipdata 保持同步）")
W("=" * 78)

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.skipdata = True

REGS = ["r%d" % i for i in range(13)] + ["sp", "lr", "pc"]

def parse_ops(op_str):
    """极简操作数切分（只按顶层逗号）"""
    out, depth, cur = [], 0, ""
    for ch in op_str:
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out

def mem_operand(t):
    """'[r1, #0x4]' / '[r1]' / '[r1, #-4]' / '[r1, r2]' -> (base, imm, indexed)"""
    t = t.strip()
    if not (t.startswith("[") and t.endswith("]")):
        return None
    inner = t[1:-1].strip()
    parts = [p.strip() for p in inner.split(",")]
    if not parts or not parts[0]:
        return None
    # 排除带 '!' 的回写不在 op_str 里（Capstone 把 ! 放在操作数末尾之外），忽略
    base = parts[0]
    if len(parts) == 1:
        return (base, 0, False)
    if len(parts) == 2 and parts[1].startswith("#"):
        try:
            return (base, int(parts[1][1:], 0), False)
        except ValueError:
            return (base, None, False)
    return (base, None, True)

def parse_imm(t):
    if t.startswith("#"):
        try:
            return int(t[1:], 0) & 0xFFFFFFFF
        except ValueError:
            return None
    return None

STORE_MN = {"str", "strb", "strh", "strd", "stm", "stmia", "stmdb", "push"}
MCR_MN = {"mcr", "mcrr", "mrrc", "mrc"}

# 关注的目标基址
def watch(base_addr):
    return base_addr is not None and (
        0xC0000000 <= base_addr <= 0xC000FFFF or
        0xFFFF0000 <= base_addr <= 0xFFFFFFFF or
        0x00000000 <= base_addr <= 0x0000FFFF or
        0x00100000 <= base_addr <= 0x00300000 or
        0x01000000 <= base_addr <= 0x01100000 or
        0x40000000 <= base_addr <= 0x40C00000 or
        0x02000000 <= base_addr <= 0x0300F000 or
        0x00100000 <= base_addr <= 0x001FFFFF)

const = {}           # reg -> known 32-bit constant (本段内)
truncated = 0
n_ins = 0
n_data = 0

stores_magic_word = []      # 写 0xC0001FFC / 0xC0001FF8 的
stores_magic_val = []       # 写值 == 0xA55A5AA5 的
stores_sram = []
stores_mpcore = []
stores_tcm = []
stores_shared10 = []
p15 = []                    # mcr/mrc p15
barriers = []               # sev/wfe/dsb/dmb/isb
movw = 0
movt = 0
const_1ffc = []             # movw/movt 组成 0xC0001FFC
const_magic = []            # movw/movt 组成 0xA55A5AA5
ldr_lit_sram = []

SKIPDATA_MN = (".byte", ".short", ".word", ".long", "udf", "invalid")

for insn in md.disasm(raw, BASE):
    n_ins += 1
    a = insn.address
    mn = insn.mnemonic
    ops = insn.op_str

    if mn in SKIPDATA_MN or mn.startswith("."):
        n_data += 1
        const.clear()
        continue

    # 分支/返回：清常量表（保守）
    is_branch = mn.startswith("b") or mn in ("cbz", "cbnz", "tbb", "tbh", "blx", "bx")
    if is_branch and not (mn in ("bic", "bfi", "bfc", "bkpt", "bl", "blx")):
        const.clear()

    o = parse_ops(ops)

    # ---- ldr rX, [pc, #imm] 载入常量 ----
    if mn in ("ldr", "ldrh", "ldrb") and len(o) == 2:
        mo = mem_operand(o[1])
        if mo and mo[0] == "pc" and mo[1] is not None:
            lit_addr = a + 8 + mo[1]
            v = rd32(lit_addr) if 0 <= off_of(lit_addr) <= N - 4 else None
            if v is not None and mn == "ldr":
                const[o[0]] = v
                if v in (0xC0001FFC, 0xC0001FF8):
                    ldr_lit_sram.append((a, lit_addr, v))
            continue

    # ---- movw / movt ----
    if mn in ("movw", "movt") and len(o) == 2:
        imm = parse_imm(o[1])
        if imm is not None:
            dst = o[0]
            if mn == "movw":
                movw += 1
                const[dst] = imm & 0xFFFF
            else:
                movt += 1
                hi = (imm & 0xFFFF) << 16
                const[dst] = hi | (const.get(dst, 0) & 0xFFFF)
            v = const[dst]
            if v == 0xC0001FFC:
                const_1ffc.append((a, mn))
            if v == 0xA55A5AA5:
                const_magic.append((a, mn))
        continue

    # ---- mov rX, #imm ----
    if mn == "mov" and len(o) == 2:
        imm = parse_imm(o[1])
        if imm is not None and o[0] in REGS:
            const[o[0]] = imm
        elif o[0] in const:
            del const[o[0]]
        continue

    # ---- 存储 ----
    if mn in ("str", "strb", "strh") and len(o) >= 2:
        val_reg = o[0]
        mo = mem_operand(o[1])
        if mo is not None and mo[1] is not None and not mo[2]:
            base_reg, imm = mo[0], mo[1]
            tv = const.get(val_reg)
            tb = const.get(base_reg)
            if tb is not None:
                tgt = (tb + imm) & 0xFFFFFFFF
                if tgt in (0xC0001FFC, 0xC0001FF8):
                    stores_magic_word.append((a, tgt, tv, insn.op_str, base_reg))
                if tv == 0xA55A5AA5:
                    stores_magic_val.append((a, tgt, insn.op_str))
                if 0xC0000000 <= tgt <= 0xC000FFFF:
                    stores_sram.append((a, tgt, tv))
                if 0xFFFF0000 <= tgt <= 0xFFFFFFFF:
                    stores_mpcore.append((a, tgt, tv))
                if 0x00000000 <= tgt <= 0x0000FFFF or 0x00100000 <= tgt <= 0x001FFFFF:
                    stores_tcm.append((a, tgt, tv))
                if 0x01000000 <= tgt <= 0x01100000:
                    stores_shared10.append((a, tgt, tv))
        continue

    # ---- mcr/mrc p15 ----
    if mn in MCR_MN:
        p15.append((a, mn, ops))
        continue

    # ---- barrier / sev / wfe ----
    if mn in ("sev", "wfe", "wfi", "dsb", "dmb", "isb", "yield"):
        barriers.append((a, mn, insn.bytes.hex()))
        continue

    # 其它写寄存器的指令：清掉对应常量（保守但不完美）
    for t in o:
        if t in const and mn not in ("cmp", "tst", "teq", "cmn"):
            del const[t]

W("扫描指令总数 = %d（其中 skipdata 数据块 %d）" % (n_ins, n_data))
W("movw 条数=%d  movt 条数=%d" % (movw, movt))
W("")
W("-- 写 0xC0001FFC / 0xC0001FF8 的 store（基址常量传播后）--")
for a, t, v, s, br in stores_magic_word:
    W("   0x%08X  目标=0x%08X 值=%s  [%s]  (base reg %s)" % (
        a, t, ("0x%08X" % v) if v is not None else "未知", s, br))
if not stores_magic_word:
    W("   （无）")
W("")
W("-- 写值 == 0xA55A5AA5 的 store --")
for a, t, s in stores_magic_val:
    W("   0x%08X  目标=0x%08X  [%s]" % (a, t, s))
if not stores_magic_val:
    W("   （无）")
W("")
W("-- movw/movt 组成 0xC0001FFC 的序列 --")
for a, m in const_1ffc:
    W("   0x%08X  %s" % (a, m))
if not const_1ffc:
    W("   （无）")
W("")
W("-- movw/movt 组成 0xA55A5AA5 的序列 --")
for a, m in const_magic:
    W("   0x%08X  %s" % (a, m))
if not const_magic:
    W("   （无）")
W("")

def dump(name, lst, fmt, limit=200):
    W("-- %s  共 %d 条 --" % (name, len(lst)))
    for item in lst[:limit]:
        W("   " + fmt(item))
    if len(lst) > limit:
        W("   ... 省略 %d 条（完整列表见下节 JSON 摘要）" % (len(lst) - limit))
    W("")

dump("SRAM 窗口 0xC0000000-0xC000FFFF 的 store", stores_sram,
     lambda t: "0x%08X  -> 0x%08X  值=%s" % (t[0], t[1], ("0x%08X" % t[2]) if t[2] is not None else "未知"))
dump("MPCore 私有区 0xFFFF0000-0xFFFFFFFF 的 store", stores_mpcore,
     lambda t: "0x%08X  -> 0x%08X  值=%s" % (t[0], t[1], ("0x%08X" % t[2]) if t[2] is not None else "未知"))
dump("ITCM/TCM 0x00000000-0x0000FFFF 与 0x00100000-0x001FFFFF 的 store", stores_tcm,
     lambda t: "0x%08X  -> 0x%08X  值=%s" % (t[0], t[1], ("0x%08X" % t[2]) if t[2] is not None else "未知"))
dump("0x01000000-0x01100000（交班字 0x0100FFF8 区）的 store", stores_shared10,
     lambda t: "0x%08X  -> 0x%08X  值=%s" % (t[0], t[1], ("0x%08X" % t[2]) if t[2] is not None else "未知"))

W("-- SEV / WFE / WFI / DSB / DMB / ISB 指令总数 = %d --" % len(barriers))
from collections import Counter
bc = Counter(b[1] for b in barriers)
W("   分布: %s" % dict(bc))
for a, mn, by in barriers[:60]:
    W("   0x%08X  %-4s bytes=%s" % (a, mn, by))
if len(barriers) > 60:
    W("   ... 共 %d 条，前 60 条如上" % len(barriers))
W("")

W("-- p15 协处理器访问（mcr/mrc/mcrr/mrrc）总数 = %d --" % len(p15))
p15_by = Counter()
for a, mn, ops in p15:
    p15_by[(mn, ops)] += 1
for (mn, ops), c in p15_by.most_common(40):
    W("   %-5s %-28s x%d" % (mn, ops, c))
W("")
W("   全部 p15 访问点（地址 -> 指令）：")
for a, mn, ops in p15[:400]:
    W("   0x%08X  %-5s %s" % (a, mn, ops))
if len(p15) > 400:
    W("   ... 共 %d 条" % len(p15))
W("")

json.dump({
    "sha256": sha, "size": N, "base": BASE,
    "magic_counts": {k: len(v) for k, v in magic_hits.items()},
    "magic_a55a5aa5_hits": [va(h) for h in magic_hits["0xA55A5AA5 (LE 小端字节序)"]],
    "stores_magic_word": stores_magic_word,
    "stores_magic_val": stores_magic_val,
    "stores_sram": stores_sram,
    "stores_mpcore": stores_mpcore,
    "stores_tcm": stores_tcm,
    "stores_shared10": stores_shared10,
    "barriers": barriers,
    "p15": p15,
    "movw": movw, "movt": movt, "n_ins": n_ins, "n_data": n_data,
}, open(os.path.join(HERE, "m23_core1_static.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
print("\n[written] %s" % OUT)
