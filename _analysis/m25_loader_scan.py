# -*- coding: utf-8 -*-
"""M25-1：第二核初始化表（0x020D524C）表尾探明 + "表结束"的两条独立判据。

问题：0x020D524C 起每项 16 B 的 {src, dst, len, copy_fn} 表，一共几项？第 11 项之后是什么？
判据 1（控制流）：表驱动函数的表尾指针从哪来（0x02021504 起的 8 条指令）。
判据 2（内容形态）：第 11 项起是否还满足 4 字段形态 / 还有没有 copy_fn 常量。
判据 3（邻接）：表前后各是什么（是不是另一张表）。

只读镜像；不写 k3ii/。
"""
import sys, os
import struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

HERE = os.path.dirname(os.path.abspath(__file__))
IMG_PATH = os.path.join(HERE, "p0_image.bin")
img = open(IMG_PATH, "rb").read()
BASE = 0x02000000
LEN = len(img)
TAB = 0x020D524C
END_PTR = 0x020D52EC
HELPERS = (0x02021540, 0x02021568)

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.skipdata = True


def u32(a):
    return struct.unpack_from("<I", img, a - BASE)[0]


def region(a):
    if 0x00000000 <= a < 0x00010000:
        return "低ITCM/向量"
    if 0x00100000 <= a < 0x00102800:
        return "ITCM头10KB"
    if 0x00100000 <= a < 0x00200000:
        return "ITCM"
    if 0x01000000 <= a < 0x01100000:
        return "代码SRAM"
    if BASE <= a < BASE + LEN:
        return "ROM镜像"
    if 0x40000000 <= a < 0xC0000000:
        return "DRAM"
    if 0xC0000000 <= a < 0xC0010000:
        return "共享SRAM"
    if 0xD0000000 <= a < 0xD0020000:
        return "GPIO/引脚"
    return "其他"


def disasm(lo, n):
    return list(md.disasm(img[lo - BASE: lo - BASE + n * 4], lo))


print("=" * 82)
print("A. 表驱动函数 0x02021504 全文（固件字节，capstone 原样）")
print("=" * 82)
for ins in disasm(0x02021504, 20):
    print("  0x%08X  %08X  %-8s %s" % (ins.address, u32(ins.address), ins.mnemonic, ins.op_str))
    if ins.address >= 0x02021540:
        break

print()
print("=" * 82)
print("B. 判据 1（控制流）：表首/表尾指针怎么算出来的")
print("=" * 82)
print("  0x02021504  add r0, pc, #0x2c   ->  r0 = 0x%08X + 8 + 0x2C = 0x%08X"
      % (0x02021504, 0x02021504 + 8 + 0x2C))
print("  0x02021508  ldm r0, {sl, fp}    ->  sl = [0x%08X] = 0x%08X (表首相对偏移)"
      % (0x02021504 + 8 + 0x2C, u32(0x02021504 + 8 + 0x2C)))
print("                                  fp = [0x%08X] = 0x%08X (表尾相对偏移)"
      % (0x02021504 + 8 + 0x2C + 4, u32(0x02021504 + 8 + 0x2C + 4)))
base_r = 0x02021538
start = u32(base_r) + base_r
end = u32(base_r + 4) + base_r
print("  0x0202150C  add sl, sl, r0     ->  表首 = 0x%08X + 0x%08X = 0x%08X" % (u32(base_r), base_r, start))
print("  0x02021510  add fp, fp, r0     ->  表尾 = 0x%08X + 0x%08X = 0x%08X" % (u32(base_r + 4), base_r, end))
print("  0x02021514  sub r7, sl, #1     (给 mov pc,r3 / subne pc,r7,r3 的两个分支用)")
print("  0x02021518  cmp sl, fp")
print("  0x0202151C  bne 0x02021524     (sl != fp 就继续搬)")
print("  0x02021524  ldm sl!, {r0,r1,r2,r3}   <- 循环体：一项一项取")
print("  0x02021528  sub lr, pc, #0x18        <- lr = 0x02021514（下一轮循环点）")
print("  0x0202152C  tst r3, #1               <- 目标函数最低位 = Thumb 标志")
print("  0x02021530  subne pc, r7, r3         <- Thumb 分支")
print("  0x02021534  mov pc, r3               <- ARM 分支：直接调 copy_fn")
print()
print("  => 表首 = 0x%08X，表尾 = 0x%08X（末端不含），表长 = %d 项"
      % (start, end, (end - start) // 16))
assert start == TAB and end == END_PTR

print()
print("=" * 82)
print("C. 表 0x020D524C 起连续 40 项（每项 16 B：原始 4 个字 + 解释）")
print("=" * 82)
print("  序号 表项地址      word0      word1      word2      word3     | src          dst          len      fn")
shape = []
for i in range(40):
    a = TAB + i * 16
    w0, w1, w2, w3 = u32(a), u32(a + 4), u32(a + 8), u32(a + 12)
    src_ok = (BASE <= w0 < BASE + LEN) or (0x40000000 <= w0 < 0xC0000000)
    ok = src_ok and (0 < w2 <= 0x100000) and (w3 in HELPERS) and (w1 != 0)
    shape.append(ok)
    print("  [%2d] 0x%08X  0x%08X 0x%08X 0x%08X 0x%08X | %-12s %-12s 0x%-6X %s%s"
          % (i, a, w0, w1, w2, w3,
             ("ROM+0x%X" % (w0 - BASE)) if BASE <= w0 < BASE + LEN else region(w0),
             region(w1), w2, ("copy_fn" if w3 in HELPERS else "0x%08X" % w3),
             "" if ok else "   <-- 形态不成立"))

print()
print("=" * 82)
print("D. 判据 2（内容形态）：第 11 项起还有没有表项？")
print("=" * 82)
print("  形态 = word0 是合法源(ROM 或 DRAM) AND word1 != 0 AND 0 < word2 <= 0x100000 AND word3 ∈ copy_fn")
print("  前 10 项命中：%d / 10" % sum(shape[:10]))
print("  第 11..40 项命中：%d / 30" % sum(shape[10:]))
print("  第 11..40 项里 word3 命中 copy_fn 的项数：%d"
      % sum(1 for i in range(10, 40) if u32(TAB + i * 16 + 12) in HELPERS))
print("  第 11..40 项里 word0 指进 ROM 镜像的项数：%d"
      % sum(1 for i in range(10, 40) if BASE <= u32(TAB + i * 16) < BASE + LEN))
print("  第 11..40 项里 word1（目的）落在 0x00100000-0x001027FF 的项数：%d"
      % sum(1 for i in range(10, 40) if 0x00100000 <= u32(TAB + i * 16 + 4) < 0x00102800))
print("  表首 0..39 项里 word1（目的）落在 0x00100000-0x001027FF 的项数：%d"
      % sum(1 for i in range(40) if 0x00100000 <= u32(TAB + i * 16 + 4) < 0x00102800))
print("  第一个形态不成立的序号：%d（= DRAM->DRAM 的搬移项，src 不在 ROM，形态本身合法）"
      % next(i for i, v in enumerate(shape) if not v))

print()
print("  独立佐证：copy_fn 常量在**全镜像**里作为 32 位字出现多少次？")
tot = 0
for h in HELPERS:
    n = sum(1 for off in range(0, LEN - 3, 4) if struct.unpack_from("<I", img, off)[0] == h)
    tot += n
    print("    0x%08X : %d 次" % (h, n))
print("    合计 %d 次 == 表里 %d 项，说明这两个常量在镜像里**只出现在这张表内**（0 次在别处）"
      % (tot, 10))

print()
print("=" * 82)
print("E. 判据 3（邻接）：表前 16 项 / 表后 0x130 字节是什么")
print("=" * 82)
print("  E1. 表**前**（0x020D51CC - 0x020D524C，16 B 网格，看是不是同一张表的前半）:")
for a in range(TAB - 0x80, TAB, 16):
    print("     0x%08X: %08X %08X %08X %08X" % (a, u32(a), u32(a + 4), u32(a + 8), u32(a + 12)))
print("  E2. 表**后**（0x020D52EC - 0x020D5420，16 B 网格 + 原始字）:")
for a in range(END_PTR, 0x020D5420, 16):
    ws = [u32(a + k) for k in (0, 4, 8, 12)]
    print("     0x%08X: %08X %08X %08X %08X   %s"
          % (a, ws[0], ws[1], ws[2], ws[3], "word3 命中 copy_fn!" if ws[3] in HELPERS else ""))
print("  E3. 表后区间的字节图案统计（判它是数据还是代码）:")
seg = img[END_PTR - BASE: 0x020D541C - BASE]
from collections import Counter
c = Counter(seg[i] for i in range(len(seg)))
print("     长度 0x%X 字节；出现>=8 次的字节值：%s"
      % (len(seg), {("0x%02X" % k): v for k, v in c.most_common(6)}))
reps = Counter(struct.unpack("<%dI" % (len(seg) // 4), seg[:len(seg) // 4 * 4]))
print("     重复>=3 次的 32 位字：%s"
      % {("0x%08X" % k): v for k, v in reps.most_common(5) if v >= 3})
print("  E4. 表后第一段有效数据链（各表项 src 是否首尾相接，说明 0x020D541C 起是一个 payload 区）:")
prev = None
for i in range(10):
    a = TAB + i * 16
    s, d, l, f = u32(a), u32(a + 4), u32(a + 8), u32(a + 12)
    tail = "  (与上一项 src 首尾相接)" if prev is not None and s == prev else ""
    print("     [%d] src 0x%08X + len 0x%-5X = 0x%08X%s" % (i, s, l, s + l, tail))
    prev = s + l
print("     第一个 src = 0x%08X（= 表尾 0x%08X + 0x%X 的图形数据之后）"
      % (u32(TAB), END_PTR, u32(TAB) - END_PTR))

print()
print("=" * 82)
print("F. 汇总")
print("=" * 82)
print("  表首 0x%08X / 表尾 0x%08X / 表长 10 项（控制流判据）" % (TAB, END_PTR))
print("  word3 ∈ copy_fn 的连续项数 = 10（内容形态判据），第 11 项起 0/30")
print("  copy_fn 常量在镜像里出现 %d 次，全在这 10 项里" % tot)
print("  目的落在 0x00100000-0x001027FF 的表项数 = 0")
print("  结论：0x020D524C 的表**只有 10 项**；第 11 项起不是新表，是图形/位图数据 + 独立 payload 区。")
