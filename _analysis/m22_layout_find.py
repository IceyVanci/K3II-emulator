# -*- coding: utf-8 -*-
"""R02 / TASK-LAYOUT 步骤 1：在镜像里找所有 BL 到 draw_string 0x0282AC54 的调用点，
并给每个调用点定出「所属函数」的范围，反汇编出来供人工判读排版形态。

只读镜像，不执行、不改任何字节。
用法：
    py _analysis/m22_layout_find.py            # 全部：调用点 + 函数体反汇编
    py _analysis/m22_layout_find.py --lite     # 只打印调用点与函数边界
"""
import sys, struct, os

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IMG = os.path.join(ROOT, "_analysis", "p0_image.bin")
BASE = 0x02000000
DRAW_STRING = 0x0282AC54
GLYPH_BLIT = 0x0282A940
GLYPH_TAB = 0x029E1170
GLYPH_DATA = 0x029E1314
PALETTE = 0x029E399C

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM


def load():
    data = open(IMG, "rb").read()
    return data


def bl_targets(data):
    """线性扫描全部 4 字节对齐字，找 BL（cond!=0xF, bits27-24==0b1011）。"""
    out = []
    n = len(data) // 4
    for i in range(n):
        w = struct.unpack_from("<I", data, i * 4)[0]
        cond = w >> 28
        if cond == 0xF:
            continue
        if ((w >> 24) & 0xF) != 0xB:
            continue
        imm24 = w & 0xFFFFFF
        if imm24 & 0x800000:
            imm24 -= 0x1000000
        target = BASE + i * 4 + 8 + imm24 * 4
        out.append((BASE + i * 4, target, w))
    return out


def word(data, addr):
    off = addr - BASE
    if off < 0 or off + 4 > len(data):
        return None
    return struct.unpack_from("<I", data, off)[0]


def is_push_lr(w):
    "STMDB sp!, {...} 且含 LR（bit14）"
    return w is not None and (w & 0xFFFF4000) == 0xE92D4000


def is_push_any(w):
    return w is not None and (w & 0xFFFF0000) == 0xE92D0000


def is_pop_pc(w):
    return w is not None and (w & 0xFFFF8000) == 0xE8BD8000


def is_bx_lr(w):
    return w == 0xE12FFF1E


def is_bx_reg(w):
    return w is not None and (w & 0x0FFFFFF0) == 0x012FFF10


def find_func_start(data, call_addr):
    """从调用点向上找最近的 push{...,lr}。返回 (start, 说明)。"""
    a = call_addr - 4
    lo = max(BASE, call_addr - 0x1000)
    while a >= lo:
        w = word(data, a)
        if is_push_lr(w):
            return a, "push{lr}"
        if is_pop_pc(w) or is_bx_lr(w):
            return a + 4, "紧邻上一函数尾部"
        a -= 4
    return None, "未找到"


def find_func_end(data, start, limit=0x1400):
    """从函数起点向下，按 push/pop 深度找收尾（pop{...,pc} / bx lr）。"""
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    md.detail = False
    depth = 0
    addr = start
    seen_push = False
    while addr < start + limit and addr < BASE + len(data):
        w = word(data, addr)
        if is_push_lr(w) or is_push_any(w):
            seen_push = True
            depth += 1
        elif is_pop_pc(w):
            depth -= 1
            if depth <= 0 and seen_push:
                return addr + 4
        elif is_bx_lr(w) and depth <= 0:
            return addr + 4
        addr += 4
    return start + limit


def disasm(data, start, end, md):
    off = start - BASE
    code = data[off:off + (end - start)]
    return list(md.disasm(code, start))


def main():
    lite = "--lite" in sys.argv
    data = load()
    print("镜像 %s  %d 字节  基址 0x%08X  覆盖到 0x%08X" %
          (IMG, len(data), BASE, BASE + len(data)))

    calls = bl_targets(data)
    hits = [(a, t, w) for (a, t, w) in calls if t == DRAW_STRING]
    print("\n=== BL 到 draw_string 0x%08X 的调用点：%d 个 ===" % (DRAW_STRING, len(hits)))
    for a, t, w in hits:
        print("  0x%08X  (word=0x%08X)" % (a, w))

    # 顺带：BL 到 glyph_blit 的
    gh = [(a, t, w) for (a, t, w) in calls if t == GLYPH_BLIT]
    print("\n=== BL 到 glyph_blit 0x%08X 的调用点：%d 个 ===" % (GLYPH_BLIT, len(gh)))
    for a, t, w in gh:
        print("  0x%08X" % a)

    # 顺带：镜像里出现 draw_string 地址字面量（函数指针表 / 间接调用）的地方
    emp = DRAW_STRING.to_bytes(4, "little")
    print("\n=== 镜像中出现 0x%08X 字面量的位置（间接调用/表） ===" % DRAW_STRING)
    n = 0
    i = data.find(emp)
    while i >= 0:
        print("  file 0x%06X -> addr 0x%08X" % (i, BASE + i))
        n += 1
        i = data.find(emp, i + 1)
    if n == 0:
        print("  （无）")

    if lite:
        print("\n=== 调用点所属函数 ===")
        for a, _, _ in hits:
            s, why = find_func_start(data, a)
            if s is None:
                print("  0x%08X: 函数起点未知" % a)
                continue
            e = find_func_end(data, s)
            print("  0x%08X  in 0x%08X..0x%08X (%d B, %s)" % (a, s, e, e - s, why))
        return

    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    for idx, (a, _, _) in enumerate(hits):
        s, why = find_func_start(data, a)
        print("\n" + "=" * 78)
        if s is None:
            print("调用点 #%d 0x%08X：函数起点未知（向上 0x1000 内无 push{lr}）" % (idx, a))
            s = a - 0x100
            e = a + 0x100
        else:
            e = find_func_end(data, s)
            print("调用点 #%d 0x%08X  所属函数 0x%08X..0x%08X (%d 字节, 起点依据: %s)"
                  % (idx, a, s, e, e - s, why))
        print("=" * 78)
        for ins in disasm(data, s, e, md):
            mark = "  <<< BL draw_string" if ins.address == a else ""
            print("  0x%08X  %-8s %s%s" % (ins.address, ins.mnemonic, ins.op_str, mark))


if __name__ == "__main__":
    main()
