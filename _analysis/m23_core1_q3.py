# -*- coding: utf-8 -*-
"""m23_core1_q3.py - 常量池数值 + 0xFFFFA040 访问器的调用者 + 日志查询。
输出 -> _analysis/m23_core1_q3.txt
"""
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
raw = open(IMG, "rb").read()
N = len(raw)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.skipdata = True
OUT = os.path.join(HERE, "m23_core1_q3.txt")
lines = []
def W(s=""):
    lines.append(s)

def off(a):
    return a - BASE
def rd32(a):
    o = off(a)
    return None if not (0 <= o <= N - 4) else int.from_bytes(raw[o:o + 4], "little")

W("# m23_core1_q3.txt  L1-b：常量池数值 / 0xFFFFA040 访问器 / 动态日志交叉")
W("")
W("=" * 74)
W("A. 关键常量池数值（实测 rd32）")
W("=" * 74)
POOLS = [
    ("复位入口 0x02000200 用的 4 个字", 0x02000440, 0x02000464),
    ("0x02000420 等待循环用的池", 0x020004F0, 0x02000500),
    ("第二核入口 0x02020100 用的池（0x02021030 起 20 字）", 0x02021030, 0x02021080),
    ("0x02020258 的 TCM 基址池", 0x020210A8, 0x020210B8),
    ("0x0202854C/0x02028564 的 0xAAAA5555 查询池", 0x02028580, 0x02028590),
    ("0x020DA080 的 0xC0001FF8 池", 0x020DA2F8, 0x020DA30C),
    ("0x020B52xx 的交接池", 0x020B5370, 0x020B5380),
    ("0x022EC3A4 的池", 0x022EC46C, 0x022EC488),
    ("0x020085xx 的 0xFFFFA040 池", 0x02008594, 0x020085A0),
    ("0x02152EB4 的 0xFFFFA040 池", 0x02152EE8, 0x02152EF0),
]
for title, lo, hi in POOLS:
    W("-- %s" % title)
    a = lo
    while a < hi:
        v = rd32(a)
        W("   0x%08X = 0x%08X %s" % (a, v, ("= %d" % v) if (v is not None and v < 0x10000) else ""))
        a += 4
    W("")

W("=" * 74)
W("B. 复位入口的 MIDR 判定（实测指令 + 池值）")
W("=" * 74)
for a in range(0x02000200, 0x02000230, 4):
    W("   word 0x%08X = 0x%08X" % (a, rd32(a)))
W("   => 0x02000210 ldr r1,[pc,#0x240] -> [0x02000458] = mask")
W("   => 0x0200021C ldr r0,[pc,#0x238] -> [0x0200045C] = 期望 MIDR")
W("   => 0x02000228 bne 0x02000420（不等则去等交班字，然后跳 0x02020100）")
W("   => 0x0200022C 起是主核路径")
W("")

W("=" * 74)
W("C. 0xFFFFA040 访问器（0x02008544 / 0x0200856C / 0x02008574 / 0x02008584）的调用者")
W("=" * 74)
TARGETS = {0x02008544: "orr 0x100000 (bit20)",
           0x02008554: "orr 0x200000 (bit21)",
           0x0200856C: "orr 0x300000 (bit20|21)",
           0x02008574: "bic 0x100000",
           0x0200857C: "bic 0x200000",
           0x02008584: "读 + and 判零 -> 返回 0/1",
           0x02152EB4: "orr 0x300000 (bit20|21) @0xFFFFA040",
           0x02152ED4: "bic (bit20/21) @0xFFFFA040"}
calls = {t: [] for t in TARGETS}
for insn in md.disasm(raw, BASE):
    if insn.mnemonic not in ("b", "bl", "blx"):
        continue
    op = insn.op_str
    if not op.startswith("#0x"):
        continue
    try:
        tgt = int(op[1:], 16)
    except ValueError:
        continue
    if tgt in calls:
        calls[tgt].append((insn.address, insn.mnemonic))
for t in sorted(TARGETS):
    W("-- 目标 0x%08X（%s）" % (t, TARGETS[t]))
    if not calls[t]:
        W("   直接 B/BL 调用点：0 处")
    else:
        for a, m in calls[t]:
            W("   %s @ 0x%08X" % (m, a))
W("")
W("注：线性扫描在数据区会产出伪命中；上列每一条都可用 m23_core1_dis.txt 的窗口复核。")
W("")

W("=" * 74)
W("D. 动态日志（P-cold，1,247 条设备写）交叉查询")
W("=" * 74)
try:
    dyn = json.load(open(os.path.join(HERE, "m23_core1_dyn.json"), encoding="utf-8"))
except Exception as e:
    W("读不到 m23_core1_dyn.json: %r" % (e,))
    open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(0)
log = dyn["log"]
W("日志条数 = %d" % len(log))
hi = [e for e in log if e[1] >= 0xFFFF0000]
W("-- 目标地址 >= 0xFFFF0000（MPCore 私有区）的写：%d 条" % len(hi))
for pc, addr, value, size in hi:
    W("   pc=0x%08X -> 0x%08X 值=0x%08X" % (pc, addr, value))
gpio = [e for e in log if 0xD0002000 <= e[1] < 0xD0003000]
W("-- 目标落在 0xD0002000..0xD0002FFF（gpio 块）的写：%d 条" % len(gpio))
for pc, addr, value, size in gpio[:30]:
    W("   pc=0x%08X -> 0x%08X 值=0x%08X" % (pc, addr, value))
W("-- 目标落在 clk 块 0xF8100000..0xF8101FFF 的写：%d 条" % len(
    [e for e in log if 0xF8100000 <= e[1] < 0xF8102000]))
W("-- 目标落在 0xF8100000 块内 0x100x 位图区（0xF8101000..0xF8101FFF）的写：%d 条" % len(
    [e for e in log if 0xF8101000 <= e[1] < 0xF8102000]))
W("-- 目标落在 0xF8102000 块（0xC00/0xC04 交接掩码）的写：%d 条" % len(
    [e for e in log if 0xF8102000 <= e[1] < 0xF8103000]))
W("   明细:")
for pc, addr, value, size in [e for e in log if 0xF8102000 <= e[1] < 0xF8103000]:
    W("     pc=0x%08X -> 0x%08X 值=0x%08X" % (pc, addr, value))
W("")
W("-- 全部 1247 条里，pc 落在 0x02000418..0x02000440（交班等待+跳第二核入口）的写：")
W("   %d 条" % len([e for e in log if 0x02000418 <= e[0] < 0x02000440]))
W("-- 全部 1247 条里，pc 落在 0x022EC3A4..0x022EC460（交班写函数）的写：")
W("   %d 条" % len([e for e in log if 0x022EC3A4 <= e[0] < 0x022EC460]))
W("")

open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
