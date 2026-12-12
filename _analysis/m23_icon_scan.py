# -*- coding: utf-8 -*-
"""R04 图标/位图侦查 · 静态第 1 步（只读镜像，不执行、不改任何字节）。

回答两件事：
  Q1  除 draw_string 之外，还有没有别的「往帧缓冲写像素」的入口？
     做法：全镜像 BL 扫描 → 找 BL 到 glyph_blit(0x0282A940) / draw_string(0x0282AC54) 的全部调用点；
           再把 0x0282A000-0x0282B400 这一「图形小模块」里的全部函数入口列出来（谁被谁调）。
  Q2  除字形表以外，代码还读美术资源区的哪些地址？
     做法：资源区 [0x029E0000,0x02A00000) 里的地址，凡是在镜像里作为 **LDR 字面量池** 被加载的，
           逐条报出 (加载指令地址, 所属函数, 目标地址)；地址字面量出现在数据里但没有任何 LDR 指向它的，也报出来。

用法：py _analysis/m23_icon_scan.py
"""
import sys, os, struct

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
GLYPH_BLIT = 0x0282A940
DRAW_STRING = 0x0282AC54
GLYPH_TAB = 0x029E1170
GLYPH_DATA = 0x029E1314
PALETTE = 0x029E399C
ART_LO, ART_HI = 0x029E0000, 0x02A00000     # 「美术资源区」按任务书取 2 MB
UI_LO, UI_HI = 0x02E38000, 0x02E51000       # UI 文本块


def load():
    return open(IMG, "rb").read()


def word(data, addr):
    off = addr - BASE
    if off < 0 or off + 4 > len(data):
        return None
    return struct.unpack_from("<I", data, off)[0]


def bl_sweep(data):
    """线性扫描全部 4 字节对齐字，解出所有 BL 的 (调用点, 目标)。"""
    out = []
    n = len(data) // 4
    fmt = struct.Struct("<I").unpack_from
    for i in range(n):
        w = fmt(data, i * 4)[0]
        if (w >> 28) == 0xF:                       # BLX(imm)/cond=0xF 除外
            continue
        if ((w >> 24) & 0xF) != 0xB:               # bits27-24 == 1011 → BL
            continue
        imm = w & 0xFFFFFF
        if imm & 0x800000:
            imm -= 0x1000000
        out.append((BASE + i * 4, BASE + i * 4 + 8 + imm * 4))
    return out


def ldr_lit_refs(data, addr):
    """找出所有「LDR 字面量」指向 addr 的指令。返回 [(指令地址, Rt, 目标)]。"""
    hits = []
    lo = max(BASE, addr - 0x2000)
    a = addr - 4
    while a >= lo:
        w = word(data, a)
        if w is not None and (w & 0x0F7F0000) == 0x051F0000:   # ldr Rt,[pc,#+/-imm12]
            imm12 = w & 0xFFF
            u = (w >> 23) & 1
            tgt = a + 8 + (imm12 if u else -imm12)
            if tgt == addr:
                hits.append((a, (w >> 12) & 0xF))
        a -= 4
    return hits


def is_push_lr(w):
    return w is not None and (w & 0xFFFF4000) == 0xE92D4000


def is_push_any(w):
    return w is not None and (w & 0xFFFF0000) == 0xE92D0000


def is_pop_pc(w):
    return w is not None and (w & 0xFFFF8000) == 0xE8BD8000


def is_bx_lr(w):
    return w == 0xE12FFF1E


def find_func_start(data, call_addr, back=0x1000):
    a = call_addr - 4
    lo = max(BASE, call_addr - back)
    while a >= lo:
        w = word(data, a)
        if is_push_lr(w):
            return a, "push{lr}"
        if is_pop_pc(w) or is_bx_lr(w):
            return a + 4, "prev-tail"
        a -= 4
    return None, "?"


def find_func_end(data, start, limit=0x1800):
    depth = 0
    seen = False
    a = start
    end = min(BASE + len(data), start + limit)
    while a < end:
        w = word(data, a)
        if is_push_lr(w) or is_push_any(w):
            seen = True
            depth += 1
        elif is_pop_pc(w):
            depth -= 1
            if depth <= 0 and seen:
                return a + 4
        elif is_bx_lr(w) and depth <= 0:
            return a + 4
        a += 4
    return start + limit


def main():
    data = load()
    print("镜像 %s  %d 字节  基址 0x%08X  末址 0x%08X"
          % (IMG, len(data), BASE, BASE + len(data)))
    calls = bl_sweep(data)
    print("全镜像 BL 候选（4 字节对齐线性扫描）：%d 条" % len(calls))

    # ---- Q1-a：两个绘图入口的调用点 ------------------------------------
    print("\n=== Q1-a  绘图入口的直接调用点 ===")
    for name, tgt in (("glyph_blit", GLYPH_BLIT), ("draw_string", DRAW_STRING)):
        h = [(a, t) for (a, t) in calls if t == tgt]
        print("  BL -> %-12s 0x%08X : %d 个" % (name, tgt, len(h)))
        for a, _ in h:
            s, why = find_func_start(data, a)
            print("      0x%08X  in 0x%08X (%s)" % (a, s, why))

    # ---- Q1-b：图形小模块的函数清单 ------------------------------------
    lo, hi = 0x0282A000, 0x0282B400
    print("\n=== Q1-b  0x%08X-0x%08X 内被 BL 调用的函数入口（图形小模块） ===" % (lo, hi))
    entries = {}
    for a, t in calls:
        if lo <= t < hi:
            entries.setdefault(t, []).append(a)
    for t in sorted(entries):
        e = find_func_end(data, t)
        print("  0x%08X..0x%08X (%4d B)  被调用 %2d 次  首次来自 0x%08X"
              % (t, e, e - t, len(entries[t]), entries[t][0]))

    # ---- Q1-c：glyph_blit / draw_string 体内的 BL（它们调谁）-----------
    print("\n=== Q1-c  绘图函数体内的出向调用 ===")
    for name, tgt in (("glyph_blit", GLYPH_BLIT), ("draw_string", DRAW_STRING)):
        e = find_func_end(data, tgt)
        inner = [(a, t) for (a, t) in calls if tgt <= a < e]
        print("  %s 0x%08X..0x%08X 出向 BL %d 条：" % (name, tgt, e, len(inner)))
        for a, t in inner:
            print("      0x%08X -> 0x%08X" % (a, t))

    # ---- Q2-a：资源区地址的字面量出现处 --------------------------------
    print("\n=== Q2-a  资源区 [0x%08X,0x%08X) 内地址作为字面量出现的全部位置 ===" % (ART_LO, ART_HI))
    lo_off = ART_LO - BASE
    hi_off = ART_HI - BASE
    n = len(data) // 4
    fmt = struct.Struct("<I").unpack_from
    found = []
    for i in range(n):
        off = i * 4
        if off < lo_off or off >= hi_off:
            continue
        a = BASE + off
        # 跳过资源区自身内部：只看「资源区之外」的字面量？不，落在资源区内部的字本身也是候选，
        # 但资源区就是数据，所以只当它被 LDR 指到时才有意义（下面统一按 LDR 过滤）。
        refs = ldr_lit_refs(data, a)
        if refs:
            found.append((a, refs))
    print("  被 LDR 字面量加载的资源区地址：%d 个" % len(found))
    for a, refs in found:
        tag = ""
        if a == GLYPH_TAB: tag = "  <- 字形偏移表"
        elif a == GLYPH_DATA: tag = "  <- 字形命令流"
        elif a == PALETTE: tag = "  <- 调色板"
        print("  0x%08X%s" % (a, tag))
        for ia, rt in refs:
            s, why = find_func_start(data, ia)
            print("      由 0x%08X 加载 (r%d)  在函数 0x%08X" % (ia, rt, s))

    # ---- Q2-b：整个 UI 文本块有没有被 LDR 指到 -------------------------
    print("\n=== Q2-b  UI 文本块 [0x%08X,0x%08X) 内被 LDR 字面量加载的地址（只列前 20） ===" % (UI_LO, UI_HI))
    cnt = 0
    for i in range(n):
        off = i * 4
        if off < UI_LO - BASE or off >= UI_HI - BASE:
            continue
        a = BASE + off
        refs = ldr_lit_refs(data, a)
        if refs:
            cnt += 1
            if cnt <= 20:
                s, _ = find_func_start(data, refs[0][0])
                print("  0x%08X  由 0x%08X 加载  函数 0x%08X" % (a, refs[0][0], s))
    print("  合计 %d 个" % cnt)


if __name__ == "__main__":
    main()
