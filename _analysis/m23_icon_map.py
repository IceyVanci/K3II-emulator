# -*- coding: utf-8 -*-
"""R04 静态第 4 步：先量出镜像里「哪一段是 ARM 代码、哪一段是数据」。

做法：按 4KB 页抽样 64 个 4 字节对齐字，用 capstone 按 ARM 解一遍，
统计「能解成非 undefined 指令」的比例（plaus）。代码页通常 > 0.85，
纯数据页明显偏低。这一步只是给后面的「取址扫描」限定代码区，
避免把数据里的随机字当成 LDR 指令（上一版 scan2 就是这个毛病）。

只读镜像。用法：py _analysis/m23_icon_map.py
"""
import sys, os, struct

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

data = open(IMG, "rb").read()
END = BASE + len(data)


def plaus_page(addr, nsample=64):
    off = addr - BASE
    chunk = data[off:off + 0x1000]
    if len(chunk) < 0x1000:
        chunk = chunk + bytes(0x1000 - len(chunk))
    step = 0x1000 // nsample
    ok = 0
    tot = 0
    for i in range(nsample):
        o = i * step
        o -= o % 4
        w = struct.unpack_from("<I", chunk, o)[0]
        tot += 1
        ins = list(md.disasm(chunk[o:o + 4], addr + o))
        if ins and ins[0].mnemonic not in ("undefined", ".word", "udf"):
            ok += 1
    return ok / float(tot)


def main():
    print("镜像 %d 字节 基址 0x%08X 末址 0x%08X" % (len(data), BASE, END))
    print("")
    print("=== 每 64KB 块的平均 ARM 解码成功率（高=代码区）===")
    print("  块基址      mean_plaus  页数>=0.85  页数<0.5")
    a = BASE
    rows = []
    while a < END:
        vals = []
        p = a
        while p < min(a + 0x10000, END):
            vals.append(plaus_page(p))
            p += 0x1000
        mean = sum(vals) / len(vals)
        hi = sum(1 for v in vals if v >= 0.85)
        lo = sum(1 for v in vals if v < 0.5)
        rows.append((a, mean, hi, lo, len(vals)))
        a += 0x10000
    for a, mean, hi, lo, n in rows:
        bar = "#" * int(mean * 40)
        print("  0x%08X  %8.3f  %4d/%d  %4d  %s" % (a, mean, hi, n, lo, bar))


if __name__ == "__main__":
    main()
