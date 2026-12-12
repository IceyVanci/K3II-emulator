# -*- coding: utf-8 -*-
"""R02 追加问题 · 第 2 步：把「有没有 解码→绘制 封装」这个负结论钉死。

四路：
  A. 镜像里有没有**明文** ASCII 菜单串（"SHARPNESS"/"SATURATION"/"ENTER"）——判断是否两套表
  B. 1061 个含 #0x1e 的指令里，哪些**紧邻 ldrb**（解码循环的必然形态）
  C. 那两段 "0x1E..0x3F" 连续字节（0x02A22B7A / 0x02EC3A0A）是什么
  D. 找「引用编码文本块 0x02DE5E88..0x02E5A000」的指针表，以及读这张表的代码
"""
import sys, struct, os, re

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IMG = os.path.join(ROOT, "_analysis", "p0_image.bin")
BASE = 0x02000000

LO, HI = 0x02DE5E88, 0x02E5A000          # 界面文本库（decode_ui.py 的语种块范围）

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM


def load():
    return open(IMG, "rb").read()


def word(data, a):
    o = a - BASE
    if o < 0 or o + 4 > len(data):
        return None
    return struct.unpack_from("<I", data, o)[0]


def is_push_lr(w):
    return w is not None and (w & 0xFFFF4000) == 0xE92D4000


def find_func_start(data, addr, maxback=0xC00):
    a = addr - 4
    lo = max(BASE, addr - maxback)
    while a >= lo:
        w = word(data, a)
        if is_push_lr(w):
            return a
        if w == 0xE12FFF1E or (w is not None and (w & 0xFFFF8000) == 0xE8BD8000):
            return a + 4
        a -= 4
    return None


IMM1E = re.compile(r"#0x1e\b")


def main():
    data = load()
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

    print("=" * 78)
    print("A. 镜像里的**明文**菜单串")
    print("=" * 78)
    for s in (b"SHARPNESS\x00", b"SATURATION\x00", b"ENTER\x00",
              b"SHARPNESS", b"SATURATION"):
        hits, i = [], data.find(s)
        while i >= 0 and len(hits) < 8:
            hits.append(BASE + i)
            i = data.find(s, i + 1)
        print("  %-14r 命中 %d 处 %s" % (s, len(hits),
              " ".join("0x%08X" % h for h in hits) or "-"))

    print("\n" + "=" * 78)
    print("B. 含 #0x1e 且 ±6 条内出现 ldrb 的窗口（解码循环候选）")
    print("=" * 78)
    # 线性扫全镜像，收集 #0x1e 指令
    hits = []
    step = 0x10000
    off = 0
    while off < len(data):
        for ins in md.disasm(data[off:off + step], BASE + off):
            if IMM1E.search(ins.op_str):
                hits.append((ins.address, ins.mnemonic, ins.op_str))
        off += step
    print("  #0x1e 指令 %d 条；下面列出窗口内有 ldrb 的：" % len(hits))
    cand = 0
    shown_funcs = set()
    for a, mn, ops in hits:
        lo = a - 6 * 4
        if lo < BASE:
            continue
        ins = list(md.disasm(data[lo - BASE: lo - BASE + 13 * 4], lo))
        has_ldrb = any(i.mnemonic == "ldrb" for i in ins)
        if not has_ldrb:
            continue
        cand += 1
        s = find_func_start(data, a)
        if s in shown_funcs:
            continue
        shown_funcs.add(s)
        if cand <= 6:
            print("\n  --- 0x%08X 所属函数起点 %s 的窗口 ---" % (a, "0x%08X" % s if s else "?"))
            for i in ins:
                mark = "  <<<" if i.address == a else ""
                print("      0x%08X  %-8s %s%s" % (i.address, i.mnemonic, i.op_str, mark))
    print("\n  窗口内有 ldrb 的 #0x1e 指令：%d 条，涉及 %d 个函数" % (cand, len(shown_funcs)))

    print("\n" + "=" * 78)
    print("C. 两段 0x1E..0x3F 连续字节是什么")
    print("=" * 78)
    for addr in (0x02A22B7A, 0x02EC3A0A):
        o = addr - BASE
        seg = data[o - 16:o + 64]
        print("\n  0x%08X（前后各若干字节）:" % addr)
        print("    " + seg[:16].hex(" "))
        print("    " + seg[16:48].hex(" "))
        print("    " + seg[48:80].hex(" "))
        # 看看这 34 字节之后紧接什么
        print("    0x1E..0x3F 起点 0x%08X 之后 8 字节: %s" % (addr, data[o + 34:o + 42].hex(" ")))
        # 若它是 256 字节解码表，则 T[b]=b-2 for b>=0x22；检查 addr+0x22 处
        print("    addr+0x22 处 8 字节: %s" % data[o + 0x22:o + 0x22 + 8].hex(" "))

    print("\n" + "=" * 78)
    print("D. 谁引用编码文本块（0x%08X..0x%08X）" % (LO, HI))
    print("=" * 78)
    ptrs = []
    for o in range(0, len(data) - 4, 4):
        v = struct.unpack_from("<I", data, o)[0]
        if LO <= v < HI:
            ptrs.append((BASE + o, v))
    print("  指向该块的字面量指针 %d 个" % len(ptrs))
    for a, v in ptrs[:24]:
        print("    loc 0x%08X -> 0x%08X" % (a, v))
    if len(ptrs) > 24:
        print("    ... 共 %d" % len(ptrs))
    # 这些指针是否连成表：看连续的地址
    if ptrs:
        base = ptrs[0][0]
        link = 0
        m = {a: v for a, v in ptrs}
        while base + 4 * link in m:
            link += 1
        print("  最长连续表：起 0x%08X，%d 项" % (ptrs[0][0], link))
    # 谁 BL 到哪里调用了读表代码（表中前几项地址不做推断，只报告）
    print("\n  说明：本步只报告指针位置；不据此推断读取代码。")


if __name__ == "__main__":
    main()
