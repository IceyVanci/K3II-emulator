# -*- coding: utf-8 -*-
"""R04 静态第 2 步：把图形小模块 0x0282A000-0x0282AD00 反汇编出来，
重点是 glyph_blit(0x0282A940) 与 draw_string(0x0282AC54)——看它们怎么取
字形表 / 字形数据 / 调色板（是字面量？还是全局指针字？还是参数？）。

只读镜像，不执行。
用法：py _analysis/m23_icon_dis.py [--full]
"""
import sys, os, struct

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
GLYPH_BLIT = 0x0282A940
DRAW_STRING = 0x0282AC54

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail = True


def load():
    return open(IMG, "rb").read()


def dis(data, start, end):
    off = start - BASE
    return list(md.disasm(data[off:off + (end - start)], start))


def lit_targets(data, start, end):
    "列出这段代码里的 LDR 字面量取值（把池里的值解出来）"
    out = []
    for ins in dis(data, start, end):
        if ins.mnemonic == "ldr" and ins.operands and ins.operands[1].type == 2:  # IMM
            pass
        # 用 capstone 的 pc-relative 解析：op_str 形如 "r0, [pc, #0x3d8]"
        if ins.mnemonic in ("ldr", "ldrh", "ldrb", "ldrsb", "ldrsh") and "[pc" in ins.op_str:
            try:
                s = ins.op_str.split("[pc,")[1].split("]")[0]
                s = s.replace("#", "").replace(" ", "").replace("+", "")
                imm = int(s, 16)
            except Exception:
                continue
            tgt = ins.address + 8 + imm
            off = tgt - BASE
            if 0 <= off + 4 <= len(data):
                v = struct.unpack_from("<I", data, off)[0]
                out.append((ins.address, ins.mnemonic, ins.op_str, tgt, v))
    return out


def main():
    full = "--full" in sys.argv
    data = load()
    print("镜像 %d 字节  基址 0x%08X\n" % (len(data), BASE))

    regions = [
        ("glyph_blit 0x0282A940", GLYPH_BLIT, 0x0282AB3C),
        ("draw_string 0x0282AC54", DRAW_STRING, 0x0282ACF8),
    ]
    for name, s, e in regions:
        print("=" * 92)
        print("%s   (%d 字节)" % (name, e - s))
        print("=" * 92)
        for ins in dis(data, s, e):
            print("  0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))

    print("\n" + "=" * 92)
    print("模块内其它函数的「取址」动作（LDR 字面量 → 值）")
    print("=" * 92)
    for s, e, tag in ((0x0282A000, 0x0282A010, "A000"),
                      (0x0282A010, 0x0282A020, "A010"),
                      (0x0282A0C4, 0x0282A32C, "A0C4"),
                      (0x0282A350, 0x0282A3A8, "A350"),
                      (0x0282A3A8, 0x0282A3F0, "A3A8"),
                      (0x0282A480, 0x0282A914, "A480"),
                      (0x0282A938, 0x0282A940, "A938"),
                      (0x0282AD28, 0x0282AD6C, "AD28")):
        lits = lit_targets(data, s, e)
        print("  0x%08X-0x%08X (%s) 字面量 %d 个" % (s, e, tag, len(lits)))
        for ia, mn, ops, tgt, v in lits[:12]:
            print("      0x%08X  %-6s %-22s -> [0x%08X]=0x%08X" % (ia, mn, ops, tgt, v))

    # 整段 0x0282A000-0x0282AD00 的字面量汇总：哪些落在 0x029E0000-0x02A00000
    print("\n=== 0x0282A000-0x0282AD00 全段中，指向 0x029E0000-0x02A00000 或 0x02E3xxxx 的字面量 ===")
    n = 0
    for ia, mn, ops, tgt, v in lit_targets(data, 0x0282A000, 0x0282AD00):
        if 0x029E0000 <= v < 0x02A00000 or 0x02E30000 <= v < 0x02E60000:
            n += 1
            print("  0x%08X  %-6s %-22s pool@0x%08X -> 0x%08X" % (ia, mn, ops, tgt, v))
    if n == 0:
        print("  （无）")


if __name__ == "__main__":
    main()
