# -*- coding: utf-8 -*-
"""m23_core1_dis.py - L1-b 反汇编窗口取证（只读）。
输出 -> _analysis/m23_core1_dis.txt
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
raw = open(IMG, "rb").read()
N = len(raw)
OUT = os.path.join(HERE, "m23_core1_dis.txt")
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

lines = []
def W(s=""):
    lines.append(s)

def off(a):
    return a - BASE

def rd32(a):
    o = off(a)
    if 0 <= o <= N - 4:
        return int.from_bytes(raw[o:o + 4], "little")
    return None

def dis_range(lo, hi, note="", mark=()):
    W("--- 0x%08X .. 0x%08X  %s" % (lo, hi, note))
    code = raw[off(lo):off(hi)]
    for insn in md.disasm(code, lo):
        m = ""
        if insn.address in mark:
            m = "   <<<<<"
        W("  0x%08X  %-8s %-8s %s%s" % (insn.address,
                                        insn.bytes.hex(), insn.mnemonic,
                                        insn.op_str, m))
    W("")

W("# m23_core1_dis.txt  L1-b 反汇编取证（image=_analysis/p0_image.bin sha256=%s）"
  % hashlib.sha256(raw).hexdigest().upper()[:32])
W("")

# ================================================================= Q1 主体
W("#" * 78)
W("# Q1  写 0xA55A5AA5 到 0xC0001FFC 的现场：0x022EC3A4 函数及其调用者")
W("#" * 78)
W("字面量池实测：0x022EC474 = 0x%08X（= 0xA55A5AA5）；0x022EC470 起 8 个字的池：" % rd32(0x022EC474))
for a in range(0x022EC468, 0x022EC48C, 4):
    W("   0x%08X = 0x%08X" % (a, rd32(a)))
W("")
W("0x022EC3A4 前 0x20 字节（找函数头/前一条指令）：")
dis_range(0x022EC390, 0x022EC3A8, "writer 函数头附近")
W("== store 点前后各 60 条左右（0x022EC31C .. 0x022EC4A4，共 ~100 条）==")
dis_range(0x022EC31C, 0x022EC4A4, "含 str r0,[r1] 交班写 (0x022EC3BC) 与 wfi (0x022EC460)",
          mark=(0x022EC3BC, 0x022EC3B4, 0x022EC3B8, 0x022EC460, 0x022EC474))
W("== 调用者：0x022E80F0 .. 0x022E8160 ==")
dis_range(0x022E80F0, 0x022E8160, "唯一 B/BL 调用点 0x022E813C（实测已执行）",
          mark=(0x022E813C,))
W("== 另一个把 0xA55A5AA5 写进 0xC0001FF8 / 0x0100FFF8 的现场 0x020B5290.. ==")
dis_range(0x020B5290, 0x020B52D0, "0x020B52AC/0x020B52B4 双写",
          mark=(0x020B52AC, 0x020B52B4))
W("   池: 0x020B5374 = 0x%08X , 0x020B5378 = 0x%08X" % (rd32(0x020B5374), rd32(0x020B5378)))
W("")

# ================================================================= Q2 位设置 API
W("#" * 78)
W("# Q2  位设置 API：0x02122A08，及其外部唯一调用点 0x021256C8")
W("#" * 78)
dis_range(0x02122A00, 0x02122A50, "位设置 API 函数体", mark=(0x02122A44, 0x02122A38, 0x02122A2C))
dis_range(0x021256A0, 0x02125700, "外部调用点 0x021256C8（实测 LR=0x021256CC）", mark=(0x021256C8,))
W("  0x02122A08 是否可直接由 ldr 池取得基址：检查 0x02122A04..0x02122A10 的 PC 相对取数")
for a in range(0x02122A00, 0x02122A30, 4):
    W("   word 0x%08X = 0x%08X" % (a, rd32(a)))
W("")

# ================================================================= Q3
W("#" * 78)
W("# Q3  SEV / DSB / MCR p15 / 第二核释放序列")
W("#" * 78)
W("-- 原始字节检索（ARM 态精确编码）--")
PATS = [
    ("SEV  ARMv7  0xE320F004", 0xE320F004),
    ("WFE  ARMv7  0xE320F002", 0xE320F002),
    ("WFI  ARMv7  0xE320F003", 0xE320F003),
    ("DSB  ARMv7  0xF57FF04F", 0xF57FF04F),
    ("DMB  ARMv7  0xF57FF05F", 0xF57FF05F),
    ("ISB  ARMv7  0xF57FF06F", 0xF57FF06F),
    ("MCR  p15,c7,c10,4 (CP15DSB) 0xEE07 0F5A", 0xEE070F5A),
    ("MCR  p15,c7,c10,5 (CP15DMB) 0xEE07 0F5B", 0xEE070F5B),
    ("MCR  p15,c7,c5,4  (CP15ISB) 0xEE07 0F56", 0xEE070F56),
]
for name, v in PATS:
    pat = v.to_bytes(4, "little")
    hits, i = [], 0
    while True:
        i = raw.find(pat, i)
        if i < 0:
            break
        hits.append(BASE + i)
        i += 1
    W("   %-40s 次数=%-4d %s" % (name, len(hits),
                                  " ".join("0x%08X" % h for h in hits[:10])))
W("")

W("-- 全镜像里出现的 0xFFFFxxxx 字面量（MPCore 私有区/SCU 候选）--")
from collections import Counter
c = Counter()
for o in range(0, N - 4, 4):
    v = int.from_bytes(raw[o:o + 4], "little")
    if 0xFFF00000 <= v <= 0xFFFFFFFF and (v & 0xFFFF0000) == 0xFFFF0000:
        c[v] += 1
for v, k in sorted(c.items()):
    W("   0x%08X x%d" % (v, k))
W("")

W("-- 写 MPCore 私有区的 3 个现场 --")
dis_range(0x02008540, 0x020085A0, "0x02008564 写/读 0xFFFFA040", mark=(0x0200855C, 0x02008564, 0x02008584))
dis_range(0x02152EA0, 0x02152F00, "0x02152EC4/0x02152EE4 写 0xFFFFA040", mark=(0x02152EC4, 0x02152EE4))
W("   池: 0x0200858C = 0x%08X , 0x02008590 = 0x%08X" % (rd32(0x0200858C), rd32(0x02008590)))
W("")

W("-- 复位入口 0x02000200 与 A9 正常路径 0x0200022C..0x02000460 --")
dis_range(RESET := 0x02000200, 0x02000220, "复位入口（第一件事：写 0xC0001FFC=0xFFFFFFFF）")
dis_range(0x02000400, 0x02000460, "MIDR 判定后的分支：A9 路径从 0x02000414 走；0x02000418+ 才是等交班字的那条",
          mark=(0x02000414, 0x02000424, 0x02000434))
W("")

W("-- 第二核入口 0x02020100 前 40 条（镜像里确实有它）--")
dis_range(0x02020100, 0x020201C0, "C-Core 启动代码（A9 不跳这里）",
          mark=(0x0202010C, 0x0202012C))
W("")

# ---- 字面量引用：谁 ldr 到这些地址 ----
W("-- 谁用 PC 相对 LDR 载入这些关键常量（全镜像扫描）--")
targets = [0xC0001FFC, 0xC0001FF8, 0x0100FFF8, 0x02020100, 0x00000000,
           0xFFFF0000, 0xFFFFA040, 0x00100000]
found = {t: [] for t in targets}
for insn in md.disasm(raw, BASE):
    mn = insn.mnemonic
    if mn != "ldr":
        continue
    op = insn.op_str
    if "[pc," not in op:
        continue
    # 取 imm
    try:
        imm = int(op.split("#")[-1].rstrip("]"), 0)
    except ValueError:
        continue
    nxt = insn.address + insn.size
    # ARM：PC = 当前指令地址 + 8
    lit = insn.address + 8 + imm
    v = rd32(lit)
    if v in found:
        found[v].append((insn.address, op, lit))
for t in targets:
    W("   常量 0x%08X  引用 %d 处: %s" % (
        t, len(found[t]),
        " ".join("0x%08X(%s->0x%08X)" % (a, o, l) for a, o, l in found[t][:12])))
W("")
W("-- movw/movt 组合出这些关键常量（全镜像成对扫描，±32 字节窗口）--")
hw = []
for o in range(0, N - 4, 4):
    w = int.from_bytes(raw[o:o + 4], "little")
    if (w & 0xFFF00000) == 0xE3000000:      # movw
        rd = (w >> 12) & 0xF
        imm = ((w >> 16) & 0xF) << 12 | (w & 0xFFF)
        hw.append((BASE + o, "movw", rd, imm))
    elif (w & 0xFFF00000) == 0xE3400000:    # movt
        rd = (w >> 12) & 0xF
        imm = ((w >> 16) & 0xF) << 12 | (w & 0xFFF)
        hw.append((BASE + o, "movt", rd, imm))
W("   movw/movt 指令总数（字节级，含数据区误判）=%d" % len(hw))
pairs = []
for i in range(len(hw) - 1):
    a, k, rd, imm = hw[i]
    if k != "movw":
        continue
    for j in range(i + 1, min(i + 9, len(hw))):
        b, k2, rd2, imm2 = hw[j]
        if b - a > 32:
            break
        if k2 == "movt" and rd2 == rd:
            val = (imm2 << 16) | imm
            pairs.append((a, b, val))
            break
W("   成对（movw+movt 同寄存器，≤32 字节内）构造出的常量个数 = %d" % len(pairs))
for t in targets:
    hit = [(a, b) for a, b, v in pairs if v == t]
    W("   常量 0x%08X 由 movw/movt 构造: %s" % (
        t, (" ".join("0x%08X/0x%08X" % (a, b) for a, b in hit)) if hit else "无"))
W("   （另有 %d 个成对常量，列举前 25 个值）" % len(pairs))
for a, b, v in pairs[:25]:
    W("      0x%08X+0x%08X -> 0x%08X" % (a, b, v))
W("")

open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("total lines:", len(lines))
print("\n".join(lines))
