# -*- coding: utf-8 -*-
"""R02 / TASK-LAYOUT 步骤 1c：为「4 个 draw_string 调用点都是薄封装」这一判断补上下文证据。

做四件事：
  A. 反汇编封装内部用到的辅助函数（取 fb/stride、以及 bl 0x27114c4 链）
  B. 读封装里 pc 相对字面量指向的字符串（判断是不是常量占位串）
  C. 统计每个封装被哪些 BL 直接调用（➜ 真正的定位/居中逻辑在调用方）
  D. 扫镜像里出现的封装地址字面量（虚表 / 函数指针表）

只读镜像。
"""
import sys, struct, os

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IMG = os.path.join(ROOT, "_analysis", "p0_image.bin")
BASE = 0x02000000
DRAW_STRING = 0x0282AC54

WRAPPERS = [
    ("W0", 0x025C9744, 0x025C97BC),
    ("W1", 0x0269F430, 0x0269F4DC),
    ("W2", 0x0283EDF4, 0x0283EE6C),
    ("W3", 0x02862880, 0x02862900),
]
HELPERS = [0x27114C4, 0x2707650, 0x27DB54C, 0x27DB554, 0x282A938, 0x26FEB30, 0x26FEBAC]

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM


def load():
    return open(IMG, "rb").read()


def word(data, addr):
    off = addr - BASE
    if off < 0 or off + 4 > len(data):
        return None
    return struct.unpack_from("<I", data, off)[0]


def cstr(data, addr):
    off = addr - BASE
    out = b""
    for i in range(200):
        if off + i >= len(data):
            break
        c = data[off + i]
        if c == 0:
            break
        out += bytes([c])
    return out.decode("latin-1")


def is_push_lr(w):
    return w is not None and (w & 0xFFFF4000) == 0xE92D4000


def find_func_start(data, addr, maxback=0x400):
    a = addr - 4
    lo = max(BASE, addr - maxback)
    while a >= lo:
        w = word(data, a)
        if is_push_lr(w):
            return a
        if word(data, a) == 0xE12FFF1E or (w is not None and (w & 0xFFFF8000) == 0xE8BD8000):
            return a + 4
        a -= 4
    return None


def bl_sites(data):
    out = {}
    n = len(data) // 4
    for i in range(n):
        w = struct.unpack_from("<I", data, i * 4)[0]
        if (w >> 28) == 0xF:
            continue
        if ((w >> 24) & 0xF) != 0xB:
            continue
        imm = w & 0xFFFFFF
        if imm & 0x800000:
            imm -= 0x1000000
        t = BASE + i * 4 + 8 + imm * 4
        out.setdefault(t, []).append(BASE + i * 4)
    return out


def main():
    data = load()
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    calls = bl_sites(data)

    print("=" * 78)
    print("A. 封装内部辅助函数")
    print("=" * 78)
    for h in HELPERS:
        s = find_func_start(data, h)
        if s is None:
            print("\n-- 0x%08X : 起点未定 --" % h)
            s = h - 16
        off = s - BASE
        ins = list(md.disasm(data[off:off + 0x80], s))
        print("\n-- 0x%08X (起点 0x%08X) --" % (h, s))
        for i in ins[:24]:
            print("   0x%08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
            if i.address == h:
                break

    print("\n" + "=" * 78)
    print("B. 封装里的 pc 相对字面量（字符串）")
    print("=" * 78)
    lits = [(0x025C97F4, 0x210, "W0 邻函数 0x025C97D4"),
            (0x0269F4AC, 0x238, "W1 分支 'flag!=0' 用的字符串"),
            (0x028628F8, 0x18C, "W3 分支 'y!=0' 用的字符串"),
            (0x02862924, 0x164, "W3 邻函数")]
    for pc, imm, why in lits:
        tgt = pc + 8 + imm
        print("  %-34s 0x%08X -> 0x%08X  %r" % (why, pc, tgt, cstr(data, tgt)))

    # 另外把 W0/W1/W2/W3 内部所有 add rN,pc,#imm 都算一遍
    print("\n  各封装内 add rN, pc, #imm 全局扫描：")
    for name, s, site in WRAPPERS:
        off = s - BASE
        for i in md.disasm(data[off:off + (site + 8 - s)], s):
            if i.mnemonic == "add" and ", pc, " in i.op_str:
                try:
                    imm = int(i.op_str.split("#")[1], 0)
                except Exception:
                    continue
                tgt = i.address + 8 + imm
                print("    %s 0x%08X -> 0x%08X  %r" % (name, i.address, tgt, cstr(data, tgt)))

    print("\n" + "=" * 78)
    print("C. 每个封装的直接 BL 调用方（真正的 x/y 由调用方算）")
    print("=" * 78)
    for name, s, site in WRAPPERS:
        cl = calls.get(s, [])
        print("\n  %s 0x%08X : %d 个直接 BL 调用方" % (name, s, len(cl)))
        for a in cl[:40]:
            print("      0x%08X" % a)
        if len(cl) > 40:
            print("      ... 共 %d" % len(cl))

    print("\n" + "=" * 78)
    print("D. 镜像里出现的封装地址字面量（虚表 / 间接调用）")
    print("=" * 78)
    for name, s, site in WRAPPERS:
        pat = s.to_bytes(4, "little")
        hits = []
        i = data.find(pat)
        while i >= 0 and len(hits) < 20:
            hits.append(BASE + i)
            i = data.find(pat, i + 1)
        print("  %s 0x%08X : %d 处 %s" % (name, s, len(hits),
                                          " ".join("0x%08X" % h for h in hits)))


if __name__ == "__main__":
    main()
