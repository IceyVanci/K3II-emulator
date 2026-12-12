# -*- coding: utf-8 -*-
"""R04 静态第 11 步（收尾）：把报告要引用的数字全部量出来。

  A. 美术资源区里「代码直接用到」的最高地址 -> 得到「有人用」和「没人用」的分界线
  B. 0x029E7B00（16 位递增）与 0x029F0000（32 位递增）这两段到底是什么形态
  C. 绘图函数地址有没有作为字面量出现（= 有没有函数指针表 / 间接调用路径）
  D. UI 文本块被代码取到的地址样例

只读镜像。用法：py _analysis/m23_icon_final.py
"""
import sys, os, struct

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
data = open(IMG, "rb").read()
END = BASE + len(data)
W = struct.Struct("<I").unpack_from


def code_pages():
    s = set()
    a = BASE
    while a < END:
        off = a - BASE
        for o in range(0, 0x1000 - 3, 4):
            if (struct.unpack_from("<I", data, off + o)[0] & 0xFFFF4000) == 0xE92D4000:
                s.add(a)
                break
        a += 0x1000
    return s


CP = code_pages()


def refs():
    out = []
    for i in range(len(data) // 4):
        a = BASE + i * 4
        if (a & ~0xFFF) not in CP:
            continue
        w = W(data, i * 4)[0]
        if (w >> 28) == 0xF:
            continue
        if (w & 0x0F7F0000) == 0x051F0000:
            imm = w & 0xFFF
            u = (w >> 23) & 1
            pool = a + 8 + (imm if u else -imm)
            if BASE <= pool <= END - 4:
                out.append((a, W(data, pool - BASE)[0]))
        elif (w & 0x0FFF0000) == 0x024F0000:
            out.append((a, a + 8 + (w & 0xFFF)))
        elif (w & 0x0FFF0000) == 0x022F0000:
            out.append((a, a + 8 - (w & 0xFFF)))
    return out


def func_start(site, back=0x2000):
    x = site - 4
    lo = max(BASE, site - back)
    while x >= lo:
        if (W(data, x - BASE)[0] & 0xFFFF4000) == 0xE92D4000:
            return x
        x -= 4
    return None


R = refs()
tgt = {}
for site, t in R:
    if BASE <= t < END:
        tgt.setdefault(t, []).append(site)


def main():
    print("代码取址指令 %d 条，镜像内不重复目标 %d 个" % (len(R), len(tgt)))

    print("")
    print("=== A. 美术资源区 [0x029E0000,0x02A00000) 内被代码取到的地址：最高 15 个 ===")
    sel = sorted(t for t in tgt if 0x029E0000 <= t < 0x02A00000)
    print("  命中 %d 个；最低 0x%08X，最高 0x%08X" % (len(sel), sel[0], sel[-1]))
    for t in sel[-15:]:
        print("    0x%08X  %d 处  函数 0x%08X" % (t, len(tgt[t]), func_start(tgt[t][0]) or 0))
    print("")
    print("  -> 0x%08X 之后直到区尾 0x029FFFFC 再无任何代码直接取到的地址" % (sel[-1] + 1))
    print("     即「没人用」的字节数 = %d (%.1f%% of 2MB 区间)"
          % (0x02A00000 - (sel[-1] + 1), 100.0 * (0x02A00000 - sel[-1] - 1) / 0x20000))

    print("")
    print("=== B1. 0x029E7B00 起（16 位递增序列）形态 ===")
    v = struct.unpack_from("<64H", data, 0x029E7B00 - BASE)
    print("  前 24 个 16 位值:", " ".join("0x%04X" % x for x in v[:24]))
    # 找这段递增到哪里停
    off = 0x029E7B00 - BASE
    prev = None
    n = 0
    while off + 2 <= len(data):
        x = struct.unpack_from("<H", data, off)[0]
        if prev is not None and x <= prev:
            break
        prev = x
        n += 1
        off += 2
    print("  连续严格递增的 16 位元素 %d 个，止于 0x%08X（值 0x%04X）" % (n, BASE + off, prev))
    print("  之后 16 字节:", " ".join("%02X" % b for b in data[off:off + 16]))
    print("  是否被代码取到：%s" % ("是" if (BASE + off - 2 * n) in tgt else "否"))

    print("")
    print("=== B2. 0x029F0000 起（32 位递增序列）形态 ===")
    w32 = struct.unpack_from("<32I", data, 0x029F0000 - BASE)
    print("  前 32 个 32 位值:", " ".join("0x%X" % x for x in w32[:32]))
    off = 0x029F0000 - BASE
    prev = None
    n = 0
    while off + 4 <= len(data):
        x = struct.unpack_from("<I", data, off)[0]
        if prev is not None and x < prev:
            break
        prev = x
        n += 1
        off += 4
    print("  单调不减的 32 位元素 %d 个，止于 0x%08X（值 0x%X）" % (n, BASE + off, prev))
    print("  这一段是否被任何代码取到（任一条目）：%s"
          % ("是" if any(t in tgt for t in range(0x029F0000, 0x029F0000 + n * 4, 4)) else "否"))

    print("")
    print("=== C. 绘图函数地址在镜像里作为字面量出现几次（函数指针表检测） ===")
    for name, a in (("glyph_blit", 0x0282A940), ("draw_string", 0x0282AC54),
                    ("glyph_ptr 0x0282ACF8", 0x0282ACF8),
                    ("W0 0x025C9744", 0x025C9744), ("W1 0x0269F430", 0x0269F430),
                    ("W2 0x0283EDF4", 0x0283EDF4), ("W3 0x02862880", 0x02862880)):
        b = struct.pack("<I", a)
        pos = []
        i = data.find(b)
        while i >= 0:
            pos.append(i)
            i = data.find(b, i + 1)
        print("  0x%08X %-18s 字面量出现 %d 次%s" % (a, name, len(pos),
              ("  位置: " + ", ".join("0x%08X" % (BASE + p) for p in pos[:6])) if pos else ""))

    print("")
    print("=== D. UI 文本块 [0x02E38000,0x02E51000) 被代码取到的地址（前 10）===")
    ui = sorted(t for t in tgt if 0x02E38000 <= t < 0x02E51000)
    print("  共 %d 个" % len(ui))
    for t in ui[:10]:
        b = data[t - BASE:t - BASE + 24]
        print("    0x%08X  %d 处  函数 0x%08X  首字节 %s"
              % (t, len(tgt[t]), func_start(tgt[t][0]) or 0,
                 " ".join("%02X" % x for x in b)))


if __name__ == "__main__":
    main()
