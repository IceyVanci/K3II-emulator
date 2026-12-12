# -*- coding: utf-8 -*-
"""R02 追加问题 · 第 3 步：精确找「把编码文本解码成 ASCII」的代码。

三路（一次全镜像扫描）：
  A. 立即数过滤器：只保留 add/sub/rsb/mov/... 且操作数**恰为 #0x1e** 的指令
     （排除 lsl #0x1e / ldrb [rX,#0x1e] 这类噪声），再按所属函数聚类，
     报告函数里 ldrb/strb 数量、是否 bl 到绘制函数。
  B. 24 位内是否藏着 256 字节解码表：T[b] = b+0x1E (b<=0x21) / b-2 (其它)
     用 T[0x30]=='N'、T[0x51]=='O'、T[0x02]==' '、T[0x0F]=='-' 四个点先筛。
  C. 谁引用「指向编码文本块的指针字」：ldr rX,[pc,#imm] 落到这些指针字上 → 消费方代码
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

ALU = ("add", "adds", "sub", "subs", "rsb", "rsbs", "mov", "movs", "orr", "and", "bic", "eor")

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


# ---- 立即数解析（"mov r1, #0x1e" / "add r0, r1, #0x1e" / "sub r0, r1, #0x1e"）----
IMM_RE = re.compile(r"#(0x[0-9a-fA-F]+|\d+)\b")


def last_imm(ops):
    ms = IMM_RE.findall(ops)
    if not ms:
        return None
    try:
        return int(ms[-1], 0)
    except Exception:
        return None


def main():
    data = load()
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

    print("=" * 78)
    print("A. 操作数恰为 #0x1e 的 ALU 指令（真正的解码常量）")
    print("=" * 78)
    alu1e = []
    ldr_lits = []          # (addr, target_of_literal)
    for ins in md.disasm(data, BASE):
        mn = ins.mnemonic
        if mn in ALU and last_imm(ins.op_str) == 0x1E:
            alu1e.append((ins.address, mn, ins.op_str))
        if mn == "ldr" and "[pc," in ins.op_str:
            ldr_lits.append((ins.address, last_imm(ins.op_str)))

    print("  操作数=#0x1e 的 ALU 指令：%d 条" % len(alu1e))
    byfunc = {}
    for a, mn, ops in alu1e:
        s = find_func_start(data, a)
        byfunc.setdefault(s, []).append((a, mn, ops))
    print("  分布在 %d 个函数里\n" % len(byfunc))

    flagged = 0
    for s, hs in sorted(byfunc.items(), key=lambda kv: (kv[0] is None, kv[0] or 0)):
        if s is None:
            continue
        # 函数范围：到第一个 pop{...pc} 或 0x400 字节
        end = s + 0x400
        for i in range(0, 0x400, 4):
            w = word(data, s + i)
            if w is not None and (w & 0xFFFF8000) == 0xE8BD8000:
                end = s + i + 4
                break
        off = s - BASE
        ins = list(md.disasm(data[off:off + (end - s)], s))
        nldrb = sum(1 for i in ins if i.mnemonic == "ldrb")
        nstrb = sum(1 for i in ins if i.mnemonic == "strb")
        calls = {}
        for i in ins:
            if i.mnemonic == "bl":
                try:
                    t = int(i.op_str.lstrip("#"), 16)
                except Exception:
                    continue
                for nm2, ad in DRAW.items():
                    if t == ad:
                        calls.setdefault(nm2, []).append(i.address)
        if nldrb == 0 and nstrb == 0 and not calls:
            continue
        flagged += 1
        print("  0x%08X..0x%08X #0x1e×%d  ldrb=%d strb=%d  调用=%s"
              % (s, end, len(hs), nldrb, nstrb, ",".join(calls) or "-"))
        for a, mn, ops in hs[:6]:
            print("       0x%08X  %-6s %s" % (a, mn, ops))
    print("\n  有 ldrb/strb/绘制调用的被标记函数：%d 个" % flagged)

    print("\n" + "=" * 78)
    print("B. 24 字符 256 字节解码表扫描（T[b]=b+0x1E (b<=0x21) / b-2）")
    print("=" * 78)
    n = len(data)
    cand = []
    for o in range(0, n - 256):
        if data[o + 0x30] == 0x4E and data[o + 0x51] == 0x4F and data[o + 0x02] == 0x20:
            cand.append(o)
    print("  粗筛命中（T[0x30]=N, T[0x51]=O, T[0x02]=' '）：%d 处" % len(cand))
    good = []
    for o in cand:
        ok = all(data[o + b] == (((b + 0x1E) & 0xFF) if b <= 0x21 else ((b - 2) & 0xFF))
                 for b in range(256))
        if ok:
            good.append(o)
    for o in good[:8]:
        print("    ✅ 完整解码表 @ 0x%08X" % (BASE + o))
    if not good:
        print("    ❌ 没有完整匹配的 256 字节解码表（前 8 处粗筛候选见下，供核对）")
        for o in cand[:8]:
            print("      0x%08X: %s" % (BASE + o, data[o:o + 16].hex(" ")))

    print("\n" + "=" * 78)
    print("C. 谁引用「指向编码文本块的指针字」（ldr rX,[pc,#imm] → 指针字）")
    print("=" * 78)
    ptrword = set()
    for o in range(0, n - 4, 4):
        v = struct.unpack_from("<I", data, o)[0]
        if LO <= v < HI:
            ptrword.add(BASE + o)
    print("  指向编码文本块的指针字：%d 个" % len(ptrword))
    consumers = {}
    for a, imm in ldr_lits:
        if imm is None:
            continue
        tgt = a + 8 + imm
        if tgt in ptrword:
            s = find_func_start(data, a)
            consumers.setdefault(s, []).append((a, tgt))
    print("  加载这类指针字的指令落在 %d 个函数里" % len(consumers))
    for s, hs in sorted(consumers.items(), key=lambda kv: (kv[0] is None, kv[0] or 0))[:25]:
        print("    0x%08X  %d 处  %s" % (s if s else 0, len(hs),
              " ".join("0x%08X->0x%08X" % (a, t) for a, t in hs[:4])))
    if len(consumers) > 25:
        print("    ... 共 %d 个" % len(consumers))


if __name__ == "__main__":
    main()
