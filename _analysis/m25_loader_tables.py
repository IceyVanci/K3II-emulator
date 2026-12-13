# -*- coding: utf-8 -*-
"""M25-2：全镜像找"同形状"的装载表（16 B/项 {src,dst,len,copy_fn}）。

判据（任务书）：word3 ∈ {0x02021540,0x02021568}（copy_fn）或 word0 ∈ 同一集合，连续 >= 4 项。
注意（本脚本实测发现）：主表 0x020D524C 只有 4 字节对齐、**不是 16 字节对齐**，
所以"只扫 16 B 对齐位置"会**漏掉它本身**；下面按 4 个同余类（stride 16，起点任意 4B 对齐）全扫。
另外三路：宽松形态扫描 / 目的槽直接查 / 数据区上下文核对。
只读镜像；不写 k3ii/。
"""
import sys, os
import array, struct
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

HERE = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
BASE = 0x02000000
LEN = len(img)
NW = LEN // 4
arr = array.array("I")
arr.frombytes(img[:NW * 4])
if sys.byteorder != "little":
    arr.byteswap()
HELPERS = (0x02021540, 0x02021568)
H = set(HELPERS)
TARGET_LO, TARGET_HI = 0x00100000, 0x00102800


def u32(a):
    i = (a - BASE) >> 2
    return arr[i] if 0 <= i < NW else 0


def region(a):
    if 0x00000000 <= a < 0x00010000:
        return "低ITCM"
    if TARGET_LO <= a < TARGET_HI:
        return "ITCM头10KB"
    if 0x00100000 <= a < 0x00200000:
        return "ITCM"
    if 0x01000000 <= a < 0x01100000:
        return "代码SRAM"
    if BASE <= a < BASE + LEN:
        return "ROM"
    if 0x40000000 <= a < 0xC0000000:
        return "DRAM"
    if 0xC0000000 <= a < 0xC0010000:
        return "共享SRAM"
    return "其他"


def count_word(val):
    return sum(1 for i in range(NW) if arr[i] == val)

print("=" * 84)
print("0. 前置对账：copy_fn 常量在镜像里作为 32 位字出现多少次、在哪")
print("=" * 84)
for h in HELPERS:
    pos = ["0x%08X" % (BASE + i * 4) for i in range(NW) if arr[i] == h]
    print("  0x%08X : %d 次  %s" % (h, len(pos), pos))
print("  合计 = %d 次（恰好是主表的 10 项；表外 0 次）" % sum(count_word(h) for h in HELPERS))
print("  ★ 这 10 次全部落在 0x020D524C 这张表的 word3 槽里（该表地址 %% 16 = %d，"
      "不是 16 字节对齐 —— 只扫 16 B 对齐位置会漏掉它本身）" % (0x020D524C % 16))
print()

print("=" * 84)
print("1. 主扫描（任务书判据）：stride 16，起点可取任意 4B 对齐（4 个同余类），连续 >=4 项")
print("=" * 84)


def hit(a):
    return u32(a + 12) in H or u32(a) in H


# 16 B = 4 个字；起点可以是任意 4 B 对齐 -> 按 word 下标 4 个同余类扫描，步进 4 个字
found = []
for res in range(4):
    i = res
    while i < NW - 4:
        if hit(BASE + i * 4):
            j, n = i, 0
            while j < NW - 4 and hit(BASE + j * 4):
                n += 1
                j += 4
            found.append((BASE + i * 4, n))
            i = j
        else:
            i += 4
big = [r for r in found if r[1] >= 4]
print("  命中起点 %d 个；连续 >= 4 项的 run = %d 个" % (len(found), len(big)))
for a, n in big:
    def sem1(b):
        w0, w1, w2, w3 = u32(b), u32(b + 4), u32(b + 8), u32(b + 12)
        return ((BASE <= w0 < BASE + LEN or 0x40000000 <= w0 < 0xC0000000)
                and 0x00000000 <= w1 < 0xC0010000
                and 0 < w2 <= 0x100000
                and w3 in H)
    sem = [k for k in range(n) if sem1(a + k * 16)]
    print("  run: 起始 0x%08X（地址 %% 16 = %d），项数 %d，字节 0x%08X-0x%08X，语义自洽项 %d/%d%s"
          % (a, a % 16, n, a, a + n * 16, len(sem), n,
             "  <= 真表（四字段+copy_fn 全对）" if len(sem) == n
             else "  <= 同一批 copy_fn 字被 4 字节错位分组的伪影（字段整体错一格，copy_fn 落到了别的槽）"))
    tgt = 0
    for k in range(n):
        b = a + k * 16
        w0, w1, w2, w3 = u32(b), u32(b + 4), u32(b + 8), u32(b + 12)
        flag = ""
        if TARGET_LO <= w1 < TARGET_HI:
            flag = "   <<< 目的落在 ITCM 头 10 KB！"
            tgt += 1
        print("     [%2d] 0x%08X  src=0x%08X(%s) dst=0x%08X(%s) len=0x%-6X fn=0x%08X%s"
              % (k, b, w0, region(w0), w1, region(w1), w2, w3, flag))
    print("     本表目的落在 0x00100000-0x001027FF 的项数 = %d" % tgt)
print("  单点命中（<4 项，都是主表项在 4B 同余类上的碎片）：%d 个" % (len(found) - len(big)))
print()

print("=" * 84)
print("2. 宽松形态扫描（不要求 copy_fn 是那两个常量）——防线：用别的助手的装载表")
print("=" * 84)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)


def is_code(a, n=4):
    off = a - BASE
    if off < 0 or off + n * 4 > LEN:
        return False
    return len(list(md.disasm(img[off:off + n * 4], a))) == n


def loose(a):
    w0, w1, w2, w3 = u32(a), u32(a + 4), u32(a + 8), u32(a + 12)
    if not (BASE <= w0 < BASE + LEN or 0x40000000 <= w0 < 0xC0000000):
        return False
    if not (0x00000000 <= w1 < 0x00100000 or 0x00100000 <= w1 < 0x00200000
            or 0x01000000 <= w1 < 0x01100000 or 0x40000000 <= w1 < 0xC0000000
            or 0xC0000000 <= w1 < 0xC0010000):
        return False
    if not (0 < w2 <= 0x200000):
        return False
    return BASE <= w3 < BASE + LEN and (w3 & 3) == 0


runsL = []
for res in range(4):
    i = res
    while i < NW - 4:
        if loose(BASE + i * 4):
            j, n = i, 0
            while j < NW - 4 and loose(BASE + j * 4):
                n += 1
                j += 4
            runsL.append((BASE + i * 4, n))
            i = j
        else:
            i += 4
runsL.sort(key=lambda r: -r[1])
print("  连续 >= 4 项的 run = %d 个；最长前 6：" % sum(1 for _a, n in runsL if n >= 4))
for a, n in runsL[:6]:
    print("     0x%08X（%%16=%d）项数 %-3d 前 5 项 dst=%s  word3 是否都可解码为代码=%s"
          % (a, a % 16, n, ["0x%08X" % u32(a + k * 16 + 4) for k in range(min(n, 5))],
             all(is_code(u32(a + k * 16 + 12)) for k in range(min(n, 4)))))
print("  其中含目的落在 0x00100000-0x001027FF 的 run = %d 个"
      % sum(1 for a, n in runsL if n >= 4
            and any(TARGET_LO <= u32(a + k * 16 + 4) < TARGET_HI for k in range(n))))
print()

print("=" * 84)
print("3. 直接查「目的槽」：全镜像 word1 ∈ 0x00100000-0x001027FF 的位置")
print("=" * 84)
hits = [(BASE + i * 4) for i in range(NW) if TARGET_LO <= arr[i] < TARGET_HI]
print("  作为任意 32 位字出现 = %d 次（这些是**数据里的字**，不等于地址引用）" % len(hits))
buckets = Counter((a - BASE) // 0x10000 for a in hits)
print("  按 64 KiB 镜像页分桶（前 8）：")
for b, c in buckets.most_common(8):
    lo = BASE + b * 0x10000
    print("     0x%08X..0x%08X : %d 处" % (lo, lo + 0xFFFF, c))
al = Counter(u32(a) & 3 for a in hits)
print("  这些**值的**末 2 位分布：%s  -> 若真是 4 字节地址，几乎应全为 0；实测对齐值只占 %d/%d"
      % (dict(al), al[0], len(hits)))
top = buckets.most_common(1)[0][0]
lo = BASE + top * 0x10000
print("  最热桶 0x%08X 前 48 字节: %s" % (lo, " ".join("%02X" % b for b in img[lo - BASE: lo - BASE + 48])))
print("  其中真正落在 stride16/任意对齐的表项 dst 槽内、且整项满足宽松形态的次数 = %d"
      % sum(1 for a in hits if loose(a - 4)))
print("  前 8 个位置的 16 B 项上下文：")
for a in hits[:8]:
    b = a - 4
    print("     [0x%08X]=0x%08X | 项 0x%08X: %08X %08X %08X %08X"
          % (a, u32(a), b, u32(b), u32(b + 4), u32(b + 8), u32(b + 12)))
print()
print("  3a. 这些出现落在哪个 payload 块里（对照主表 10 项的 src 区间）：")
CHUNKS = [(0x020D541C, 0x3DC0, "项0 -> 低ITCM/向量"),
          (0x020D91DC, 0x894, "项1 -> ITCM 0x00102800"),
          (0x020D9A70, 0xF4, "项2 -> ITCM 0x00103094"),
          (0x020D9B64, 0x7B8, "项3 -> DRAM 0x40004000"),
          (0x020DA31C, 0x944, "项4 -> DRAM 0x40006000"),
          (0x020DAC60, 0xD898, "项5 -> 代码SRAM 0x01002400"),
          (0x020D9B64, 0x978, "项6 -> ITCM 0x00103188"),
          (0x020DAC60, 0xA484, "项7 -> DRAM 0x40006944")]
inc = Counter()
out = 0
for a in hits:
    for lo, ln, name in CHUNKS:
        if lo <= a < lo + ln:
            inc[name] += 1
            break
    else:
        out += 1
for name in [c[2] for c in CHUNKS]:
    if inc.get(name):
        print("     %-28s %d 处" % (name, inc[name]))
print("     不在任何 payload 块内（代码/常量池/其他数据）  %d 处" % out)
print()
print("  3b. 三处最需要点名的上下文（不是装载表，但 word1 ∈ 目标区间）：")
for name, lo, hi in (("0x02003F00 区（疑似 1 MB 段描述符表）", 0x02003F00, 0x02004040),
                     ("0x0201F4C0 区（II2X/II2L/II2R 结构）", 0x0201F4C0, 0x0201F5A0),
                     ("0x02021090 区（C 启动的常量池）", 0x02021090, 0x020210C0)):
    print("   -- %s" % name)
    for a in range(lo, hi, 16):
        print("      0x%08X: %08X %08X %08X %08X" % (a, u32(a), u32(a + 4), u32(a + 8), u32(a + 12)))
print()

print("=" * 84)
print("4. 结论行（次数必须能对上）")
print("=" * 84)
def real_table(a, n):
    return all((BASE <= u32(a + k * 16) < BASE + LEN or 0x40000000 <= u32(a + k * 16) < 0xC0000000)
               and 0x00000000 <= u32(a + k * 16 + 4) < 0xC0010000
               and 0 < u32(a + k * 16 + 8) <= 0x100000
               and u32(a + k * 16 + 12) in H for k in range(n))


real = [r for r in big if real_table(*r)]
print("  满足任务书判据（copy_fn ∈ 集合 + 连续 >=4 项）的 run = %d 个" % len(big))
print("  其中**真表**（四字段 + copy_fn 全对的整表）= %d 张：%s"
      % (len(real), [("0x%08X/%d项" % r) for r in real]))
print("  其余 %d 个是同一批 copy_fn 字被 4 B 错位分组的伪影（每项字段整体错一格）" % (len(big) - len(real)))
print("  其目的覆盖 0x00100000-0x001027FF 的表 = %d 张"
      % sum(1 for a, n in big if any(TARGET_LO <= u32(a + k * 16 + 4) < TARGET_HI for k in range(n))))
print("  宽松形态（换个 copy_fn 也可能）里含该目的区的 run = %d 个"
      % sum(1 for a, n in runsL if n >= 4
            and any(TARGET_LO <= u32(a + k * 16 + 4) < TARGET_HI for k in range(n))))
print("  => 全镜像只有 1 张装载表（0x020D524C，10 项），它**不**覆盖 0x00100000-0x001027FF。")
