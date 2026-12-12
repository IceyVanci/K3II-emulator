# -*- coding: utf-8 -*-
"""R04 静态第 9 步：
  A. 交叉检验：既「含 32bpp 字存储循环」又「取了资源区/高 ROM 数据指针」的函数
     —— 如果存在位图 blitter，它必然落在这个交集里。
  B. 图形小模块里剩下的几个函数（0x0282ACF8 字形表第二消费者 / 0x0282A0C4 / 0x0282A480）
     各自在干什么。

只读镜像。用法：py _analysis/m23_icon_mod.py
"""
import sys, os, struct

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
data = open(IMG, "rb").read()
END = BASE + len(data)
W = struct.Struct("<I").unpack_from
GLYPH_BLIT = 0x0282A940
DRAW_STRING = 0x0282AC54
PALETTE = 0x029E399C

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)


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


def func_start(site, back=0x2000):
    x = site - 4
    lo = max(BASE, site - back)
    while x >= lo:
        if (W(data, x - BASE)[0] & 0xFFFF4000) == 0xE92D4000:
            return x
        x -= 4
    return None


def part_a():
    print("=== A. 「字存储循环」∩「取高 ROM 数据指针」===")
    stores = {}
    for i in range(len(data) // 4):
        w = W(data, i * 4)[0]
        if (w >> 28) == 0xF:
            continue
        if (w & 0x0FF00FFF) == 0x04800004:
            fs = func_start(BASE + i * 4)
            if fs is not None:
                stores.setdefault(fs, []).append(BASE + i * 4)
    print("  含 str Rt,[Rn],#4 的函数 %d 个" % len(stores))

    # 每个函数取了哪些高 ROM 数据地址（0x02900000 以上，排除调色板本身）
    refs_by_func = {}
    for i in range(len(data) // 4):
        a = BASE + i * 4
        if (a & ~0xFFF) not in CP:
            continue
        w = W(data, i * 4)[0]
        if (w >> 28) == 0xF:
            continue
        tgt = None
        if (w & 0x0F7F0000) == 0x051F0000:
            imm = w & 0xFFF
            u = (w >> 23) & 1
            pool = a + 8 + (imm if u else -imm)
            if BASE <= pool <= END - 4:
                tgt = W(data, pool - BASE)[0]
        elif (w & 0x0FFF0000) == 0x024F0000:
            tgt = a + 8 + (w & 0xFFF)
        elif (w & 0x0FFF0000) == 0x022F0000:
            tgt = a + 8 - (w & 0xFFF)
        if tgt is None or not (BASE <= tgt < END):
            continue
        if tgt < 0x02900000:
            continue
        fs = func_start(a)
        if fs is not None:
            refs_by_func.setdefault(fs, set()).add(tgt)

    inter = sorted(set(stores) & set(refs_by_func))
    print("  两者交集（既有字存储循环、又取 0x02900000+ 数据指针）: %d 个" % len(inter))
    for fs in inter[:25]:
        tg = sorted(refs_by_func[fs])
        print("    0x%08X  字存储 %d 处  取数据 %d 个: %s"
              % (fs, len(stores[fs]), len(tg),
                 ", ".join("0x%08X" % x for x in tg[:5])))
    print("")
    print("  说明：glyph_blit=0x%08X 是否在交集里：%s"
          % (GLYPH_BLIT, "是" if GLYPH_BLIT in inter else "否"))
    print("  （glyph_blit 取的 0x0290xxxx 以上地址：%s）"
          % ", ".join("0x%08X" % x for x in sorted(refs_by_func.get(GLYPH_BLIT, []))))


def dis(start, end, label, maxn=200):
    print("")
    print("  --- %s 0x%08X-0x%08X ---" % (label, start, end))
    off = start - BASE
    n = 0
    for ins in md.disasm(data[off:off + (end - start)], start):
        print("    %08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
        n += 1
        if n >= maxn:
            print("    ...")
            break


def part_b():
    print("")
    print("=== B. 图形模块剩余函数 ===")
    dis(0x0282ACF8, 0x0282AD28, "字形表第二消费者")
    dis(0x0282AD28, 0x0282AD6C, "0x0282AD28")
    dis(0x0282A000, 0x0282A020, "0x0282A000/A010")
    dis(0x0282A0C4, 0x0282A150, "0x0282A0C4 前 0x8C 字节", 60)
    dis(0x0282A480, 0x0282A520, "0x0282A480 前 0xA0 字节", 60)


if __name__ == "__main__":
    part_a()
    part_b()
