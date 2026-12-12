# -*- coding: utf-8 -*-
"""R04 静态第 6 步：把「美术资源区」0x029E0000-0x02A00000 分区定性。

做法：先用修正后的规则（LDR 取池里的**值**，ADR 用立即数，站点限定在代码页）
拿到全部「代码取到的数据地址」，再按四个子区间统计：
  R1 0x029E0000-0x029E1170   （字形偏移表之前 4464 B）
  R2 0x029E1170-0x029E399C   （偏移表 + 命令流）
  R3 0x029E399C-0x029E3A20   （调色板）
  R4 0x029E3A20-0x02A00000   （之后 ~123 KB）
并对若干关键地址做 16 进制 dump + 全部引用点。

只读镜像。用法：py _analysis/m23_icon_art.py
"""
import sys, os, struct

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
data = open(IMG, "rb").read()
END = BASE + len(data)
W = struct.Struct("<I").unpack_from

# --- 代码页（与 map2 相同判据：含 push{...,lr} 的 4KB 页）---
code_pages = set()
a = BASE
while a < END:
    off = a - BASE
    n = 0
    for o in range(0, 0x1000 - 3, 4):
        if (struct.unpack_from("<I", data, off + o)[0] & 0xFFFF4000) == 0xE92D4000:
            n += 1
            break
    if n:
        code_pages.add(a)
    a += 0x1000


def code_refs():
    refs = []
    for i in range(len(data) // 4):
        a = BASE + i * 4
        if (a & ~0xFFF) not in code_pages:
            continue
        w = W(data, i * 4)[0]
        if (w >> 28) == 0xF:
            continue
        if (w & 0x0F7F0000) == 0x051F0000:
            imm = w & 0xFFF
            u = (w >> 23) & 1
            pool = a + 8 + (imm if u else -imm)
            if BASE <= pool <= END - 4:
                refs.append((a, W(data, pool - BASE)[0], "ldr"))
        elif (w & 0x0FFF0000) == 0x024F0000:      # add rd,pc,#imm
            refs.append((a, a + 8 + (w & 0xFFF), "adr"))
        elif (w & 0x0FFF0000) == 0x022F0000:      # sub rd,pc,#imm
            refs.append((a, a + 8 - (w & 0xFFF), "adr-"))
    return refs


def func_start(site):
    x = site - 4
    lo = max(BASE, site - 0x2000)
    while x >= lo:
        if (W(data, x - BASE)[0] & 0xFFFF4000) == 0xE92D4000:
            return x
        x -= 4
    return None


def dump(addr, n, label):
    off = addr - BASE
    print("  -- %s @0x%08X --" % (label, addr))
    for i in range(0, n, 16):
        c = data[off + i:off + i + 16]
        if not c:
            break
        print("     %08X  %-47s |%s|" % (addr + i,
              " ".join("%02X" % x for x in c),
              "".join(chr(x) if 32 <= x < 127 else "." for x in c)))


def main():
    refs = code_refs()
    tgt = {}
    for a, t, k in refs:
        if BASE <= t < END:
            tgt.setdefault(t, []).append((a, k))
    print("代码取址指令 %d 条；不重复目标 %d 个" % (len(refs), len(tgt)))

    bands = [("R1 0x029E0000-0x029E1170 表前", 0x029E0000, 0x029E1170),
             ("R2 0x029E1170-0x029E399C 偏移表+命令流", 0x029E1170, 0x029E399C),
             ("R3 0x029E399C-0x029E3A20 调色板", 0x029E399C, 0x029E3A20),
             ("R4 0x029E3A20-0x02A00000 之后", 0x029E3A20, 0x02A00000)]
    print("")
    print("=== 分区统计（代码直接取到的地址个数）===")
    for name, lo, hi in bands:
        sel = sorted(t for t in tgt if lo <= t < hi)
        print("  %-42s 引用目标 %3d 个" % (name, len(sel)))
        for t in sel[:8]:
            sits = tgt[t]
            print("      0x%08X  <- %s   (函数 0x%08X)"
                  % (t, ", ".join("0x%08X/%s" % (s, k) for s, k in sits[:3]),
                     func_start(sits[0][0]) or 0))
        if len(sel) > 8:
            print("      ... 共 %d 个，末 3 个：%s"
                  % (len(sel), ", ".join("0x%08X" % x for x in sel[-3:])))

    print("")
    print("=== 关键地址是否被代码直接取到 ===")
    for name, t in (("字形偏移表", 0x029E1170), ("字形命令流首字", 0x029E1314),
                    ("调色板", 0x029E399C), ("区首", 0x029E0000),
                    ("0x029F0000", 0x029F0000), ("区尾", 0x029FFFFC)):
        print("  0x%08X %-16s %s" % (t, name,
              ("被 %d 处取到: %s" % (len(tgt[t]), ", ".join("0x%08X" % s for s, _ in tgt[t])))
              if t in tgt else "**没有任何代码直接取到**"))

    print("")
    print("=== 被频繁引用的 R1 地址（前 20，按引用点数）===")
    r1 = [(len(v), t, v) for t, v in tgt.items() if 0x029E0000 <= t < 0x029E1170]
    for n, t, v in sorted(r1, reverse=True)[:20]:
        print("  0x%08X  %d 处  函数 %s" % (t, n, ", ".join("0x%08X" % (func_start(s) or 0) for s, _ in v[:4])))

    print("")
    print("=== dump：R1 里被引用最多的几个地址 ===")
    for n, t, v in sorted(r1, reverse=True)[:4]:
        dump(t, 48, "ref x%d" % n)
    print("")
    dump(0x029E0F00, 0x180, "R1 尾部 / 表前最后 0x170 字节")


if __name__ == "__main__":
    main()
