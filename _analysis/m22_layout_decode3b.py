# -*- coding: utf-8 -*-
"""R02 追加问题 · 第 3b 步（修正版）：上一次用 md.disasm(data) 单次遍历整镜像，
capstone 遇到首个非法字就停止迭代，导致统计为 0。本脚本用 skipdata=True 真正扫完 16.8 MB。

扫：
  A. ALU 指令且最后一个操作数 == #0x1e（排除 lsl #0x1e / ldrb [rX,#0x1e]）
  B. cmp rX, #0x21 / #0x22 / #0x40 / #0x42（解码阈值）
  C. ldr rX,[pc,#imm] 指向「指向编码文本块的指针字」→ 消费方函数
  D. 同时有 ldrb 与 strb 且很短的函数（解��循环形态）
"""
import sys, struct, os, re

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IMG = os.path.join(ROOT, "_analysis", "p0_image.bin")
BASE = 0x02000000
LO, HI = 0x02DE5E88, 0x02E5A000

DRAW = {"draw_string": 0x0282AC54, "W0": 0x025C9744, "W1": 0x0269F430,
        "W2": 0x0283EDF4, "W3": 0x02862880,
        "glyph_blit": 0x0282A940, "glyph_lookup": 0x0282ACF8}

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

ALU = {"add", "adds", "sub", "subs", "rsb", "rsbs", "mov", "movs", "movw",
       "orr", "and", "bic", "eor", "adc", "sbc"}
IMM_RE = re.compile(r"#(0x[0-9a-fA-F]+|\d+)\b")


def last_imm(ops):
    ms = IMM_RE.findall(ops)
    if not ms:
        return None
    try:
        return int(ms[-1], 0)
    except Exception:
        return None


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


def func_range(data, s, maxlen=0x600):
    for i in range(0, maxlen, 4):
        w = word(data, s + i)
        if w is not None and (w & 0xFFFF8000) == 0xE8BD8000:
            return s + i + 4
    return s + maxlen


def main():
    data = load()
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    md.skipdata = True

    alu1e, cmps, ldr_lits = [], [], []
    n_ins = 0
    for ins in md.disasm(data, BASE):
        n_ins += 1
        mn, ops = ins.mnemonic, ins.op_str
        if mn in ALU and "[" not in ops and last_imm(ops) == 0x1E:
            alu1e.append((ins.address, mn, ops))
        elif mn.startswith("cmp") and "[" not in ops:
            v = last_imm(ops)
            if v in (0x21, 0x22, 0x40, 0x42):
                cmps.append((ins.address, mn, ops, v))
        elif mn == "ldr" and "[pc," in ops:
            ldr_lits.append((ins.address, last_imm(ops)))
    print("扫过 %d 条（含 .byte 跳过项）  镜像 %d 字节" % (n_ins, len(data)))

    print("\n" + "=" * 78)
    print("A. ALU 且最后操作数 == #0x1e ：%d 条" % len(alu1e))
    print("=" * 78)
    byfunc = {}
    for a, mn, ops in alu1e:
        byfunc.setdefault(find_func_start(data, a), []).append((a, mn, ops))
    print("  分布在 %d 个函数里" % len(byfunc))
    for s in sorted([x for x in byfunc if x], key=lambda x: x)[:40]:
        hs = byfunc[s]
        end = func_range(data, s)
        ins = list(md.disasm(data[s - BASE:s - BASE + (end - s)], s))
        nldrb = sum(1 for i in ins if i.mnemonic == "ldrb")
        nstrb = sum(1 for i in ins if i.mnemonic == "strb")
        calls = []
        for i in ins:
            if i.mnemonic == "bl":
                try:
                    t = int(i.op_str.lstrip("#"), 16)
                except Exception:
                    continue
                for nm2, ad in DRAW.items():
                    if t == ad:
                        calls.append(nm2)
        print("  0x%08X..0x%08X  #0x1e×%d  %-28s ldrb=%d strb=%d 调=%s"
              % (s, end, len(hs), "; ".join("%s %s" % (m, o) for _, m, o in hs[:2]),
                 nldrb, nstrb, ",".join(sorted(set(calls))) or "-"))

    print("\n" + "=" * 78)
    print("B. cmp 解码阈值（#0x21/#0x22/#0x40/#0x42）：%d 条" % len(cmps))
    print("=" * 78)
    cf = {}
    for a, mn, ops, v in cmps:
        cf.setdefault(find_func_start(data, a), []).append((a, mn, ops, v))
    for s in sorted([x for x in cf if x], key=lambda x: x)[:30]:
        hs = cf[s]
        end = func_range(data, s)
        ins = list(md.disasm(data[s - BASE:s - BASE + (end - s)], s))
        nldrb = sum(1 for i in ins if i.mnemonic == "ldrb")
        nstrb = sum(1 for i in ins if i.mnemonic == "strb")
        print("  0x%08X..0x%08X  %-30s ldrb=%d strb=%d"
              % (s, end, "; ".join("%s %s" % (m, o) for _, m, o, _ in hs[:2]), nldrb, nstrb))

    print("\n" + "=" * 78)
    print("C. ldr rX,[pc,#imm] 指向编码文本指针字的消费方")
    print("=" * 78)
    ptrword = set()
    for o in range(0, len(data) - 4, 4):
        v = struct.unpack_from("<I", data, o)[0]
        if LO <= v < HI:
            ptrword.add(BASE + o)
    print("  指针字 %d 个；ldr-literal 指令 %d 条" % (len(ptrword), len(ldr_lits)))
    cons = {}
    for a, imm in ldr_lits:
        if imm is None:
            continue
        t = a + 8 + imm
        if t in ptrword:
            cons.setdefault(find_func_start(data, a), []).append((a, t))
    print("  命中消费方函数 %d 个" % len(cons))
    for s in sorted([x for x in cons if x], key=lambda x: x)[:20]:
        hs = cons[s]
        end = func_range(data, s)
        ins = list(md.disasm(data[s - BASE:s - BASE + (end - s)], s))
        nldrb = sum(1 for i in ins if i.mnemonic == "ldrb")
        print("    0x%08X..0x%08X  %d 处 ldrb=%d  例 %s"
              % (s, end, len(hs), nldrb,
                 " ".join("0x%08X->0x%08X" % (a, t) for a, t in hs[:3])))


if __name__ == "__main__":
    main()
