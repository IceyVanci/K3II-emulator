# -*- coding: utf-8 -*-
"""L2（v14.0 首轮）：注册 API 0x02135628 的静态调用点全量 vs 动态 4 次。

背景：内核服务注册表 120 槽，启动期只登记了 4 个（index 17/9/8/40），
动态观测到注册 API 0x02135628 被调用 4 次。若整份镜像里静态也只有 4 处调用点，
则「116 次注册所需的代码不在这份镜像里」——P1 可直接结案（B1 升级为「镜像不含该代码」）；
若静态明显更多，则代码在镜像里但未被执行，P1 仍有戏。

方法（零依赖 Ghidra）：
  1) ARM BL：cond!=0xF 且 bits27-24==0b1011，target = addr + 8 + sign_extend(imm24,24)*4
  2) ARM BLX 立即数：cond==0xF 且 bits27-25==0b101，H=bit24，target = addr + 8 + imm24*4 + H*2
  3) 字面量：4 字节对齐的字 == 0x02135628 / 0x02135629（函数指针表/间接调用）
  4) 每个调用点反查所属函数起点（向上扫 push{...,lr} 或已知边界）

用法：py _analysis/m22_l2_static_xref.py
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
TARGET = 0x02135628
# 动态实测的 4 个调用点（2026-12-09 收尾记录 §49/§50）
DYN = (0x0213B8FC, 0x0214182C, 0x02140DF0, 0x02143A4C)


def sx24(v):
    return v - 0x1000000 if v & 0x800000 else v


def is_prologue(w):
    # push {..., lr}: 0xE92Dxxxx 且 bit14 (lr) 置位
    return (w & 0xFFFF0000) == 0xE92D0000 and (w & 0x4000)


def main():
    img = open(IMG, "rb").read()
    n = len(img)
    bl, blx, lit = [], [], []
    for off in range(0, n - 3, 4):
        w = int.from_bytes(img[off:off + 4], "little")
        va = BASE + off
        cond = w >> 28
        if cond != 0xF and (w & 0x0F000000) == 0x0B000000:
            t = va + 8 + sx24(w & 0xFFFFFF) * 4
            if t == TARGET:
                bl.append(va)
        elif cond == 0xF and (w & 0xFE000000) == 0xFA000000:
            h = (w >> 24) & 1
            t = va + 8 + (w & 0xFFFFFF) * 4 + h * 2
            if t == TARGET:
                blx.append(va)
        if w in (TARGET, TARGET | 1):
            lit.append((va, w))

    def func_start(va):
        off = va - BASE
        for back in range(off - 4, max(off - 0x8000, 0), -4):
            w = int.from_bytes(img[back:back + 4], "little")
            if is_prologue(w):
                return BASE + back
        return 0

    print("镜像 %d 字节（0x%08X–0x%08X），目标 0x%08X" % (n, BASE, BASE + n, TARGET))
    print("\n== 1) 静态 BL 调用点：%d 处 ==" % len(bl))
    for va in bl:
        print("   0x%08X   (所属函数起点猜测 0x%08X)" % (va, func_start(va)))
    print("== 2) 静态 BLX 立即数调用点：%d 处 ==" % len(blx))
    for va in blx:
        print("   0x%08X" % va)
    print("== 3) 字面量池里出现的 0x%08X：%d 处 ==" % (TARGET, len(lit)))
    for va, w in lit:
        print("   0x%08X = 0x%08X" % (va, w))
    print("\n== 4) 与动态 4 次对照（ins 151826/154930/175449/224496）==")
    stat = set(bl) | set(blx)
    for va in DYN:
        hit = va in stat
        near = [s for s in stat if abs(s - va) <= 4]
        print("   动态 0x%08X -> %s%s" % (va, "静态命中" if hit else "静态未见",
                                         ("（附近有 %s）" % ["0x%08X" % x for x in near]) if near and not hit else ""))
    print("\n== 5) 结论数据 ==")
    print("   静态直接调用点 %d + BLX %d + 字面量 %d ；动态 %d" %
          (len(bl), len(blx), len(lit), len(DYN)))
    print("   静态集合里命中动态 4 个中的 %d 个" % len([v for v in DYN if v in stat]))


main()
