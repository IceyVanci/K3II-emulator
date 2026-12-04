
# -*- coding: utf-8 -*-
"""gpio_scan.py - 全镜像 32 位字面量扫描 + LDR-literal 物化点解析 + 上下文反汇编

纪律：只读 _analysis/p0_image.bin，不写任何镜像字节。
"""
import sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import numpy as np
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB

IMG_PATH = "_analysis/p0_image.bin"
BASE = 0x02000000
data = open(IMG_PATH, "rb").read()
N = len(data)
assert N % 4 == 0
nw = N // 4

def A(off): return BASE + off
def OFF(a): return a - BASE

# ---------- 1. 全镜像字: 用 little-endian 视图 ----------
words = np.frombuffer(data, dtype="<u4")           # words[i] = 地址 BASE+4i 的字

# 偶数/4 对齐位置的字就是全部 32 位字（ARM 字面量按 4 字节对齐）
addrs = (np.arange(nw, dtype=np.uint64) * 4) + BASE

def occ_of(val):
    idx = np.nonzero(words == np.uint32(val & 0xFFFFFFFF))[0]
    return [(BASE + int(i) * 4) for i in idx]

# ---------- 2. LDR-literal 物化点索引 ----------
# ARM: cond 010 P U B W L  Rn=1111 -> (w & 0x0F1F0000) == 0x051F0000
lit_arm = collections.defaultdict(list)   # target -> [(site, insn_word)]
is_ldr = ((words & np.uint32(0x0F1F0000)) == np.uint32(0x051F0000))
idx = np.nonzero(is_ldr)[0]
for i in idx:
    i = int(i)
    w = int(words[i])
    site = BASE + i * 4
    imm = w & 0xFFF
    up = (w >> 23) & 1
    tgt = site + 8 + (imm if up else -imm)
    kind = "LDRB" if (w >> 22) & 1 else "LDR"
    lit_arm[tgt].append((site, w, kind))

# Thumb16 LDR literal: (h & 0xF800) == 0x4800
# Thumb32 LDR.W literal: hw1 in {0xF8DF (T3), 0xF85F (T4), 0xF89F (LDRB), 0xF81F}
half = np.frombuffer(data, dtype="<u2")
lit_th = collections.defaultdict(list)
h16 = np.nonzero((half & np.uint16(0xF800)) == np.uint16(0x4800))[0]
for i in h16:
    i = int(i)
    site = BASE + i * 2
    imm = int(half[i]) & 0xFF
    tgt = ((site + 4) & ~3) + imm * 4
    lit_th[tgt].append((site, int(half[i]), "T16-LDR"))
for pair in (0xF8DF, 0xF85F, 0xF89F, 0xF81F):
    hh = np.nonzero(half == np.uint16(pair))[0]
    for i in hh:
        i = int(i)
        if i + 1 >= len(half):
            continue
        site = BASE + i * 2
        hw2 = int(half[i + 1])
        imm12 = hw2 & 0xFFF
        if pair in (0xF8DF, 0xF89F):
            tgt = ((site + 4) & ~3) + imm12
        else:
            u = (hw2 >> 7) & 1
            pb = hw2 & 0xFF
            if not ((hw2 >> 8) & 1):   # P must be 1 for simple literal
                continue
            tgt = (((site + 4) & ~3) + (pb if u else -pb))
        nm = {0xF8DF: "T32-LDR", 0xF85F: "T32-LDR", 0xF89F: "T32-LDRB", 0xF81F: "T32-LDRB"}[pair]
        lit_th[tgt].append((site, pair, nm))
print("[scan] 镜像 %d 字节 0x%08X, 字 %d" % (N, N, nw))
print("[scan] ARM pc-相对 LDR 物化点 %d 个; Thumb %d 个"
      % (sum(len(v) for v in lit_arm.values()), sum(len(v) for v in lit_th.values())))

def sites_of(addr):
    out = []
    for (site, w, kind) in lit_arm.get(addr, []):
        out.append((site, "ARM", kind, w))
    for (site, w, kind) in lit_th.get(addr, []):
        out.append((site, "THUMB", kind, w))
    out.sort()
    return out

# ---------- 3. 按 4KB 页聚类：所有落在给定窗口的绝对地址 ----------
def window_report(lo, hi, label, topn=40):
    m = (words >= np.uint32(lo)) & (words <= np.uint32(hi))
    ix = np.nonzero(m)[0]
    q = collections.Counter()
    addr_cnt = collections.Counter()
    for i in ix:
        a = BASE + int(i) * 4
        v = int(words[i])
        q[v & 0xFFFFF000] += 1
        addr_cnt[v] += 1
    print("\n===== 窗口 %s  0x%08X..0x%08X =====" % (label, lo, hi))
    print("命中字 %d 个, 不同地址值 %d 个, 涉及页 %d 个" % (len(ix), len(addr_cnt), len(q)))
    for page, cnt in q.most_common(topn):
        inpage = sorted([a for a in addr_cnt if (a & 0xFFFFF000) == page])
        print("  页 0x%08X  x%-4d 不同地址 %d: %s"
              % (page, cnt, len(inpage), " ".join("0x%08X" % a for a in inpage[:12])
                 + (" ..." if len(inpage) > 12 else "")))
    return addr_cnt

# ---------- 4. 对窗口内每个绝对地址给完整证据 ----------
def full_report(addr_cnt, label, limit_ctx=None):
    print("\n===== %s 逐地址证据 =====" % label)
    rows = []
    for a, cnt in sorted(addr_cnt.items(), key=lambda kv: (-kv[1], kv[0])):
        ss = sites_of(a)
        rows.append((a, cnt, ss))
    print("%-12s %-5s %-6s %s" % ("地址", "出现", "物化点", "首个物化点(模式/类型)"))
    for a, cnt, ss in rows:
        first = ss[0] if ss else None
        print("  0x%08X  x%-4d %-6d %s"
              % (a, cnt, len(ss),
                 ("0x%08X %s %s" % (first[0], first[1], first[2])) if first else "— 无 pc 相对物化"))
    return rows

def dis_around(site, mode, n_before=10, n_after=10):
    off = OFF(site)
    start = off - 4 * n_before
    if start < 0: start = 0
    starta = BASE + start
    m = CS_MODE_ARM if mode == "ARM" else CS_MODE_THUMB
    md = Cs(CS_ARCH_ARM, m)
    code = data[start: off + 4 * (n_after + 1)]
    out = []
    for ins in md.disasm(code, starta):
        mark = " <<<" if ins.address == site else ""
        out.append("    0x%08X  %-8s %s%s" % (ins.address, ins.mnemonic, ins.op_str, mark))
    return "\n".join(out)

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "wide"):
        # 全外设区粗扫：0x20000000..0x3FFFFFFF
        window_report(0x20000000, 0x3FFFFFFF, "wide [0x2..0x3]", topn=30)
        window_report(0xF0000000, 0xFFFFFFFF, "hi   [0xF..0xF]", topn=30)
        window_report(0xD0000000, 0xDFFFFFFF, "d    [0xD]", topn=15)
    if which in ("all", "300"):
        ac = window_report(0x30000000, 0x3003FFFF, "target 0x30000000..0x3003FFFF", topn=64)
        rows = full_report(ac, "0x30000000..0x3003FFFF")
        # 上下文反汇编
        print("\n----- 物化点上下文反汇编 -----")
        for a, cnt, ss in rows:
            for (site, mode, kind, w) in ss[:3]:
                print("\n[0x%08X] %s %s @0x%08X" % (a, mode, kind, site))
                print(dis_around(site, mode))
    if which in ("all", "ff"):
        ac = window_report(0xF0000000, 0xFFFFFFFF, "target 0xF0000000..0xFFFFFFFF", topn=64)
        full_report(ac, "0xF0000000..0xFFFFFFFF")
