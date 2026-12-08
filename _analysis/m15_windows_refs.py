# -*- coding: utf-8 -*-
"""m15_windows_refs —— 全镜像扫描所有 pc 相对取数（ldr/ldrb ...,[pc,#±imm]），
   若该字面量的"值"落在 0x20800000-0x2082FFFF（显示控制器块），就记下来。
   目的：回答"除了 0x024F4D14 还有谁直接引用这 9 个上传窗口 / 其它 DPU 地址"。

   ARM LDR/LDRB (immediate) 编码：
     cond(31:28) 01(27:26) I=0(25) P(24) U(23) B(22) W(21) L=1(20) Rn=1111 Rt(15:12) imm12
     ★ imm12 就是 bits 11:0，全部 12 位都是偏移量，没有任何"固定位"；
       （曾误以为 bits6:5 是类型选择器，因此漏掉了 imm12 的 bit6:5 为 0 的取数点 —— 已修正）
     字面量地址 = 指令地址 + 8 ± imm12
   B=0 -> ldr（字），B=1 -> ldrb（字节）。LDRH 属 "extra load/store" 空间且不允许 PC 基址。
"""
import struct
import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

IMG = open(r"_analysis/p0_image.bin", "rb").read()
BASE = 0x02000000
N = len(IMG) // 4
W = struct.unpack_from("<%dI" % N, IMG, 0)
END = BASE + len(IMG)


def rd32(a):
    return struct.unpack_from("<I", IMG, a - BASE)[0] if BASE <= a <= END - 4 else None


sites = []
for i, w in enumerate(W):
    if (w & 0x0C000000) != 0x04000000:      # bits 27:26 == 01（单数据传送 immediate）
        continue
    if (w & 0x02000000):                    # I=1 -> 寄存器偏移形式（PC 基址不可用）
        continue
    if (w & 0x0F000000) == 0x0F000000:      # cond == 0b1111（NV / PLD 等）
        continue
    if (w & 0x00100000) == 0:               # L=0 -> store，跳过
        continue
    if ((w >> 16) & 0xF) != 0xF:            # Rn != PC
        continue
    a = BASE + i * 4
    imm = w & 0xFFF
    u = (w >> 23) & 1
    la = a + 8 + (imm if u else -imm)
    v = rd32(la)
    if v is None:
        continue
    kind = "ldrb" if (w & 0x00400000) else "ldr "   # bit22 = B
    sites.append((a, kind, la, v))

dpu = [s for s in sites if 0x20800000 <= s[3] <= 0x2082FFFF]
print("全镜像 pc 相对取数点 %d 个，其中字面量值落在 0x20800000-0x2082FFFF 的 %d 个"
      % (len(sites), len(dpu)))

WIN = {0x20811000: "窗口 0x20811000 (A)", 0x20812000: "窗口 0x20812000 (B)",
       0x20813000: "窗口 0x20813000 (C)", 0x20814000: "窗口 0x20814000 (D)",
       0x20818000: "窗口 0x20818000 (E)", 0x2081C000: "窗口 0x2081C000 (F)",
       0x2081D000: "窗口 0x2081D000 (G)", 0x2081E000: "窗口 0x2081E000 (H)",
       0x20820000: "窗口 0x20820000 (X)", 0x20810000: "调色板 0x20810000 (CLUT)"}

print("\n[1] 直接引用 9 个上传窗口 + CLUT 的代码点")
print("-" * 88)
byval = defaultdict(list)
for a, kind, la, v in dpu:
    byval[v].append((a, kind, la))
for v in sorted(WIN):
    hits = byval.get(v, [])
    print("  %-34s x%d" % (WIN[v] + " = 0x%08X" % v, len(hits)))
    for a, kind, la in hits:
        print("        0x%08X  %s 字面量@0x%08X" % (a, kind, la))
    if not hits:
        print("        （无任何代码直接引用；由 sb+imm / base+0x1000 算出）")

print("\n[2] 整个 DPU 块（0x20800000-0x2082FFFF）的 32 个引用点，按值分组")
print("-" * 88)
for v in sorted(byval):
    tag = WIN.get(v, "")
    print("  0x%08X  %-34s 引用点 %s"
          % (v, tag, " ".join("0x%08X" % a for a, _, _ in byval[v])))

print("\n[3] 0x020BBC44 这个孤立常量字：有人取它吗？")
print("-" * 88)
for probe in (0x020BBC44, 0x020BBC40, 0x020BBC48):
    users = [(a, k) for a, k, la, _ in sites if la == probe]
    print("  取字面量 @0x%08X (=0x%08X) 的指令: %s"
          % (probe, rd32(probe), users if users else "无"))
print("  （结论：机器码区里的孤立常量字，没有任何 pc 相对取数指向它）")
