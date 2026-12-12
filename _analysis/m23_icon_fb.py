# -*- coding: utf-8 -*-
"""R04 静态第 13 步：帧缓冲全局 0x4040A8C4 的全部消费者。

fwtext.py 记：0x0282A938 = ldr r0,[pc,#0x3d8] ; bx lr，返回 0x4040A8C4（固件自己的帧缓冲变量）。
如果「谁能往界面像素缓冲里写」有唯一答案，那答案就是「谁能拿到这块地址」。
这里把三条途径全部列出来：
  1) BL 到 0x0282A938 的调用点（拿到 0x4040A8C4）
  2) 镜像里出现 0x4040A8C4 字面量的位置
  3) BL 到 0x02707650（W0/W2/W3 用的 fb getter）的调用点数量
只读镜像。
"""
import sys, os, struct

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
data = open(IMG, "rb").read()
END = BASE + len(data)
W = struct.Struct("<I").unpack_from
FBGET = 0x0282A938
FBGLOBAL = 0x4040A8C4
FBGET2 = 0x02707650


def func_start(site, back=0x2000):
    x = site - 4
    lo = max(BASE, site - back)
    while x >= lo:
        if (W(data, x - BASE)[0] & 0xFFFF4000) == 0xE92D4000:
            return x
        x -= 4
    return None


def bl_sweep():
    out = []
    for i in range(len(data) // 4):
        w = W(data, i * 4)[0]
        if (w >> 28) == 0xF:
            continue
        if ((w >> 24) & 0xF) != 0xB:
            continue
        imm = w & 0xFFFFFF
        if imm & 0x800000:
            imm -= 0x1000000
        out.append((BASE + i * 4, BASE + i * 4 + 8 + imm * 4))
    return out


def main():
    calls = bl_sweep()
    print("=== 1. BL -> 0x%08X（返回帧缓冲全局 0x%08X）===" % (FBGET, FBGLOBAL))
    hits = [(a, t) for (a, t) in calls if t == FBGET]
    print("  调用点 %d 个" % len(hits))
    for a, _ in hits:
        print("    0x%08X  在函数 0x%08X" % (a, func_start(a) or 0))

    print("")
    print("=== 2. 镜像里出现 0x%08X 字面量的位置 ===" % FBGLOBAL)
    b = struct.pack("<I", FBGLOBAL)
    pos = []
    i = data.find(b)
    while i >= 0:
        pos.append(BASE + i)
        i = data.find(b, i + 1)
    print("  %d 处" % len(pos))
    for p in pos:
        print("    0x%08X  （该地址前后 8 字节: %s）"
              % (p, " ".join("%02X" % x for x in data[p - BASE - 8:p - BASE + 12])))

    print("")
    print("=== 3. BL -> 0x%08X（fb getter，W0/W2/W3 用）===" % FBGET2)
    hits2 = [(a, t) for (a, t) in calls if t == FBGET2]
    funcs = {}
    for a, _ in hits2:
        funcs.setdefault(func_start(a), 0)
        funcs[func_start(a)] += 1
    print("  调用点 %d 个，涉及 %d 个函数" % (len(hits2), len(funcs)))
    for fs, n in sorted(funcs.items(), key=lambda kv: -kv[1])[:15]:
        print("    函数 0x%08X  %d 处" % (fs or 0, n))


if __name__ == "__main__":
    main()
