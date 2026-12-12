# -*- coding: utf-8 -*-
"""R04 静态第 16 步：报告要用的最后几个数字（字形表规模、资源区末段、UI 块字节分布）。只读镜像。"""
import sys, os, struct

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
d = open(IMG, "rb").read()
TAB, GD, PAL = 0x029E1170, 0x029E1314, 0x029E399C

n_tab = (GD - TAB) // 4
offs = struct.unpack_from("<%dI" % n_tab, d, TAB - BASE)
print("字形偏移表 0x%08X..0x%08X = %d 条 32 位条目（= (0x%X-0x%X)/4）"
      % (TAB, GD, n_tab, GD, TAB))
print("  条目最小值 0x%X，最大值 0x%X -> 命令流末端 0x%08X" % (min(offs), max(offs), GD + max(offs)))
print("  命令流区间 0x%08X..0x%08X 共 %d 字节；调色板在 0x%08X（间隔 %d 字节）"
      % (GD, GD + max(offs), max(offs), PAL, PAL - (GD + max(offs))))
print("  条目是否单调不减：%s" % all(offs[i] <= offs[i + 1] for i in range(len(offs) - 1)))
print("  前 8 条: %s" % ", ".join("0x%X" % x for x in offs[:8]))
print("  末 4 条: %s" % ", ".join("0x%X" % x for x in offs[-4:]))
print("  用于 ch=0x20..0x86 的条目数 = %d（索引 ch-0x20 = 0..%d），剩余 %d 条未被 draw_string 用到"
      % (0x86 - 0x20 + 1, 0x86 - 0x20, n_tab - (0x86 - 0x20 + 1)))

print("")
print("调色板 0x%08X 起 16 个 32 位字：" % PAL)
for i in range(16):
    v = struct.unpack_from("<I", d, PAL - BASE + i * 4)[0]
    print("   [%2d] 0x%08X  RGB=(%3d,%3d,%3d)  alpha=0x%02X"
          % (i, v, (v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF, (v >> 24) & 0xFF))

print("")
print("=== UI 文本块 0x02E38000-0x02E51000 (0x19000=%d B) 字节分布 ===" % 0x19000)
b = d[0x02E38000 - BASE:0x02E51000 - BASE]
hist = [0] * 256
for x in b:
    hist[x] += 1
low = sum(hist[:0x30])
print("  低 5 位区（<0x30）字节占比 %.1f%%  可打印 ASCII 占比 %.1f%%  最高频字节 %s"
      % (100.0 * low / len(b), 100.0 * sum(hist[0x20:0x7F]) / len(b),
         ", ".join("0x%02X:%d" % (i, hist[i]) for i in sorted(range(256), key=lambda i: -hist[i])[:6])))
print("  （若是位图，应有大量成对/阶梯型字节值；这里是「低值 + ASCII」两种主导，说明是编码文本/指针表）")

print("")
print("=== 资源区可疑「表」的排除记录 ===")
for label, a, n, fmt in (("0x029E7B00 16 位递增", 0x029E7B00, 8, "<8H"),
                         ("0x029E7AE0 字节递增", 0x029E7AE0, 8, "<8B"),
                         ("0x029F0000 32 位递增", 0x029F0000, 8, "<8I"),
                         ("0x029E104C 32 位序列", 0x029E104C, 8, "<8I")):
    v = struct.unpack_from(fmt, d, a - BASE)
    print("  %-22s @0x%08X : %s" % (label, a, " ".join(("0x%02X" if fmt.endswith("B") else "0x%X") % x for x in v)))
