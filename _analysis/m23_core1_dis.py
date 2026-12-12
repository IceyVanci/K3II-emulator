# -*- coding: utf-8 -*-
"""m23_core1_dis.py (v2) - L1-b 反汇编窗口取证（只读，skipdata + 重同步）。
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
md.skipdata = True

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
        m = "   <<<<<" if insn.address in mark else ""
        W("  0x%08X  %-8s %-8s %s%s" % (insn.address, insn.bytes.hex(),
                                        insn.mnemonic, insn.op_str, m))
    W("")

W("# m23_core1_dis.txt  L1-b 反汇编取证")
W("# image=_analysis/p0_image.bin  sha256=%s  size=%d base=0x%08X"
  % (hashlib.sha256(raw).hexdigest().upper(), N, BASE))
W("")

# ============================================================ Q1
W("#" * 78)
W("# Q1  0xA55A5AA5 -> 0xC0001FFC 的写入现场")
W("#" * 78)
W("常量池实测（0x022EC468 起 9 个字）：")
for a in range(0x022EC468, 0x022EC48C, 4):
    W("   0x%08X = 0x%08X" % (a, rd32(a)))
W("")
W("0x022EC3A4 函数的完整窗口（0x022EC300 .. 0x022EC4B0，约 110 条）：")
dis_range(0x022EC300, 0x022EC4B0,
          "writer 0x022EC3A4 全体 + 邻居（含 0x022EC460 wfi）",
          mark=(0x022EC3B4, 0x022EC3B8, 0x022EC3BC, 0x022EC460))
W("== 调用者现场：0x022E8120 前后（实测 0x022E813C bl 到 0x022EC3A4）==")
dis_range(0x022E8100, 0x022E8160, "0x022E813C = 唯一 B/BL 调用点", mark=(0x022E813C,))
W("== 再上一层调用者 0x022E7E60..0x022E7E90（实测 LR=0x022E7E78）==")
dis_range(0x022E7E50, 0x022E7E90, "0x022E7E74 bl 0x022E8128 一带", mark=(0x022E7E74,))
W("== 另一处 0xA55A5AA5 写入（0xC0001FF8 / 0x0100FFF8 双写）==")
dis_range(0x020B5290, 0x020B52D0, "0x020B52AC / 0x020B52B4", mark=(0x020B52AC, 0x020B52B4))
W("   池: 0x020B5374 = 0x%08X ; 0x020B5378 = 0x%08X ; 0x020B537C = 0x%08X"
  % (rd32(0x020B5374), rd32(0x020B5378), rd32(0x020B537C)))
W("")

# 动态日志交叉：writer 函数执行期间到底碰了哪些设备写
try:
    dyn = json.load(open(os.path.join(HERE, "m23_core1_dyn.json"), encoding="utf-8"))
    log = dyn.get("log") or []
    W("-- 动态日志交叉：pc 落在 writer 函数 [0x022EC3A4,0x022EC460) 内的设备写 --")
    sel = [e for e in log if 0x022EC3A4 <= e[0] < 0x022EC460]
    for pc, addr, value, size in sel:
        W("   pc=0x%08X 目标=0x%08X 值=0x%08X size=%d" % (pc, addr, value, size))
    if not sel:
        W("   （一次都没有）")
    W("-- 动态日志交叉：pc 落在调用者 [0x022E8100,0x022E8160) 内的设备写 --")
    sel2 = [e for e in log if 0x022E8100 <= e[0] < 0x022E8160]
    for pc, addr, value, size in sel2:
        W("   pc=0x%08X 目标=0x%08X 值=0x%08X size=%d" % (pc, addr, value, size))
    if not sel2:
        W("   （一次都没有）")
    W("-- 动态日志交叉：writer 函数返回前 0x022EC3C0..0x022EC460 的设备写（清 L2/复位/SEV 候选）--")
    sel3 = [e for e in log if 0x022EC3C0 <= e[0] < 0x022EC460]
    for pc, addr, value, size in sel3:
        W("   pc=0x%08X 目标=0x%08X 值=0x%08X size=%d" % (pc, addr, value, size))
    W("")
except Exception as e:
    W("（读 m23_core1_dyn.json 失败: %r）" % (e,))
    W("")

# ============================================================ Q2
W("#" * 78)
W("# Q2  位设置 API 0x02122A08 的语义与其唯一调用点")
W("#" * 78)
dis_range(0x02122A08, 0x02122A70, "位设置 API 全体（含解锁收尾）",
          mark=(0x02122A3C, 0x02122A40, 0x02122A44))
W("== 唯一外部调用点 0x021256C0 一带（实测 LR=0x021256CC，经函数指针 blx r2）==")
dis_range(0x02125690, 0x021256D4, "0x021256C8 blx r2 进入位设置 API", mark=(0x021256C8,))
W("== 0x02122A18 的 bl 0x026D592C（进/出临界区候选）==")
dis_range(0x026D592C, 0x026D5970, "被位设置 API 在 store 之前调用")
W("")

# ============================================================ Q3
W("#" * 78)
W("# Q3  第二核释放/入口线索")
W("#" * 78)
W("-- MPCore 私有区 0xFFFFA040 的三个现场 --")
dis_range(0x02008540, 0x02008594, "0x0200855C 读 / 0x02008564 写 0xFFFFA040",
          mark=(0x0200855C, 0x02008564, 0x02008584))
W("   0x02008584 附近的池：")
for a in range(0x02008580, 0x020085A0, 4):
    W("      0x%08X = 0x%08X" % (a, rd32(a)))
W("   0x02152EB4 附近的池：")
for a in range(0x02152EE0, 0x02152F00, 4):
    W("      0x%08X = 0x%08X" % (a, rd32(a)))
dis_range(0x02152EB0, 0x02152EF0, "0x02152EC4 orr bits20|21 / 0x02152EE4 bic bits20|21",
          mark=(0x02152EC4, 0x02152EE4))
W("")
W("-- 复位入口 0x02000200..0x02000260 --")
dis_range(0x02000200, 0x02000260, "复位入口：先写 0xC0001FFC=0xFFFFFFFF")
W("-- MIDR 判定后的分支 0x02000400..0x02000460 --")
dis_range(0x02000400, 0x02000460, "0x02000414 = A9 走出去；0x02000420+ 才是等交班字",
          mark=(0x02000414, 0x02000424, 0x02000434))
W("-- 第二核入口 0x02020100..0x02020130 --")
dis_range(0x02020100, 0x02020130, "C-Core 启动代码开头（A9 不跳这里）",
          mark=(0x0202010C,))
W("")

# ---- PC 相对 LDR 全量扫描（修好的版本）----
W("-- 谁用 PC 相对 LDR 载入关键常量（全镜像，skipdata 扫描）--")
targets = [0xC0001FFC, 0xC0001FF8, 0x0100FFF8, 0x02020100, 0x00100000,
           0xFFFF0000, 0xFFFFA040, 0xA55A5AA5, 0xC0000000]
found = {t: [] for t in targets}
n_ldr = 0
for insn in md.disasm(raw, BASE):
    if insn.mnemonic != "ldr":
        continue
    n_ldr += 1
    op = insn.op_str
    if "[pc," not in op or "#" not in op:
        continue
    try:
        imm = int(op.rsplit("#", 1)[1].rstrip("]"), 0)
    except ValueError:
        continue
    lit = insn.address + 8 + imm
    v = rd32(lit)
    if v in found:
        found[v].append((insn.address, insn.op_str, lit))
W("   全镜像 ldr 指令数（含数据区误判）=%d" % n_ldr)
for t in targets:
    W("   常量 0x%08X 的 pc 相对 ldr 引用 %d 处" % (t, len(found[t])))
    for a, o, l in found[t][:16]:
        W("        0x%08X  ldr %-14s -> 池 0x%08X" % (a, o, l))
W("")

open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("lines:", len(lines))
for i, l in enumerate(lines):
    print(l)
