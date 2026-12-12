# -*- coding: utf-8 -*-
"""R04 第一步（只读）：先看清 0x029E0000-0x02A00000「美术资源区」与
0x02E38000-0x02E51000「UI 文本块」里到底放了什么字节。

不改镜像、不改产品代码。输出只有控制台文字。
"""
import sys, os, struct, math

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
GLYPH_TAB = 0x029E1170
GLYPH_DATA = 0x029E1314
PALETTE = 0x029E399C

def ent(b):
    if not b:
        return 0.0
    c = [0] * 256
    for x in b:
        c[x] += 1
    n = float(len(b))
    h = 0.0
    for v in c:
        if v:
            p = v / n
            h -= p * math.log(p, 2)
    return h

def main():
    data = open(IMG, "rb").read()
    print("镜像 %d 字节  基址 0x%08X  末址 0x%08X" % (len(data), BASE, BASE + len(data)))
    print("美术区 0x029E0000 -> file 0x%06X" % (0x029E0000 - BASE))
    print("UI 块  0x02E38000 -> file 0x%06X" % (0x02E38000 - BASE))

    def d(addr, n, label):
        off = addr - BASE
        b = data[off:off + n]
        print("\n--- %s  @0x%08X (file 0x%06X) %d B  H=%.2f ---" % (label, addr, off, n, ent(b)))
        for i in range(0, len(b), 16):
            chunk = b[i:i + 16]
            hexs = " ".join("%02X" % x for x in chunk)
            asc = "".join(chr(x) if 32 <= x < 127 else "." for x in chunk)
            print("  %08X  %-47s  |%s|" % (addr + i, hexs, asc))

    # 1) 美术资源区：按 64 KB 分块的熵与零比例，先摸结构
    print("\n=== 0x029E0000-0x02A00000 逐 64KB 熵/零比/非零字比 ===")
    print("    起址        熵   零比  非零字比  前16字节")
    a = 0x029E0000
    while a < 0x02A00000:
        off = a - BASE
        b = data[off:off + 0x10000]
        if len(b) < 0x10000:
            b = b + b"\x00" * (0x10000 - len(b))
        nz = sum(1 for x in b if x)
        nzw = 0
        for i in range(0, 0x10000, 4):
            if b[i:i + 4] != b"\x00\x00\x00\x00":
                nzw += 1
        print("  0x%08X  %5.2f  %5.2f  %5.1f%%  %s" % (
            a, ent(b), 1.0 - nz / 65536.0, 100.0 * nzw / 16384.0,
            " ".join("%02X" % x for x in b[:16])))
        a += 0x10000

    # 2) 已知三个表/数据的邻居
    d(GLYPH_TAB - 0x40, 0x120, "字形偏移表 0x029E1170 前 0x40 + 表头")
    d(GLYPH_DATA - 0x20, 0x100, "字形命令流 0x029E1314 开头")
    d(PALETTE - 0x40, 0x100, "调色板 0x029E399C 附近")

    # 3) UI 文本块
    print("\n=== 0x02E38000-0x02E51000 逐 16KB 熵/可打印比 ===")
    a = 0x02E38000
    while a < 0x02E51000:
        off = a - BASE
        b = data[off:off + 0x4000]
        pr = sum(1 for x in b if 32 <= x < 127 or x == 10 or x == 13)
        print("  0x%08X  H=%5.2f  可打印=%5.1f%%  前16=%s" % (
            a, ent(b), 100.0 * pr / len(b),
            " ".join("%02X" % x for x in b[:16])))
        a += 0x4000
    d(0x02E38000, 0x100, "UI 块开头")
    d(0x02E51000 - 0x80, 0x100, "UI 块末尾")

if __name__ == "__main__":
    main()
