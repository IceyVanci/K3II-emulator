# -*- coding: utf-8 -*-
"""R02 追加问题：镜像里有没有「把界面文本库的编码串解码成 ASCII 再交给 draw_string」的封装？

编码（_analysis/decode_ui.py）：首字符 c-0x1E；其余 c>=0x40 → c+2；其余 c<0x40 → c-0x1E。
所以解码方向的有效判据是**立即数 0x1E(30) 与 2 与 0x40(64)** 出现在 ldrb/strb 循环附近。

本脚本三路搜：
  A. 全镜像线性扫（ARM），找 op_str 里出现立即数 0x1e 的指令 → 按所属函数聚类
     → 报告该函数里有没有 ldrb/strb、有没有 cmp #0x40、有没有 bl 到 4 个封装/draw_string
  B. 搜解码表形态的字节序列（0x1E,0x1F,0x20,...,0x3F,0x20,0x21,...）
  C. 反过来：对 4 个封装 + draw_string 的所有直接调用方，看谁的前置窗口里有 0x1e / 0x40 / ldrb
只读镜像。
"""
import sys, struct, os, re

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IMG = os.path.join(ROOT, "_analysis", "p0_image.bin")
BASE = 0x02000000
DRAW_STRING = 0x0282AC54

TARGETS = {
    "draw_string 0x0282AC54": 0x0282AC54,
    "W0 0x025C9744": 0x025C9744,
    "W1 0x0269F430": 0x0269F430,
    "W2 0x0283EDF4": 0x0283EDF4,
    "W3 0x02862880": 0x02862880,
}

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


def sweep(data, md):
    "线性扫描全镜像，返回所有含立即数 0x1e 的指令。"
    hits = []
    step = 0x40 * 4 * 256          # 0x10000 字节
    total = len(data)
    off = 0
    while off < total:
        chunk = data[off:off + step]
        for ins in md.disasm(chunk, BASE + off):
            if IMM1E.search(ins.op_str):
                hits.append((ins.address, ins.mnemonic, ins.op_str))
        off += step
    return hits


def bl_map(data):
    m = {}
    n = len(data) // 4
    for i in range(n):
        w = struct.unpack_from("<I", data, i * 4)[0]
        if (w >> 28) == 0xF or ((w >> 24) & 0xF) != 0xB:
            continue
        imm = w & 0xFFFFFF
        if imm & 0x800000:
            imm -= 0x1000000
        m.setdefault(BASE + i * 4 + 8 + imm * 4, []).append(BASE + i * 4)
    return m


def func_has(data, md, start, end, calls, targets):
    "函数体里有哪些关键特征。"
    off = start - BASE
    ins = list(md.disasm(data[off:off + (end - start)], start))
    feats = {"ldrb": [], "strb": [], "cmp40": [], "add2": [], "sub2": [],
             "calls": {}, "imm1e": []}
    for i in ins:
        if i.mnemonic in ("ldrb", "ldrbeq", "ldrbne"):
            feats["ldrb"].append(i.address)
        elif i.mnemonic == "strb":
            feats["strb"].append(i.address)
        if i.mnemonic in ("cmp", "cmpne", "cmpeq", "cmphs", "cmplo") and "#0x40" in i.op_str:
            feats["cmp40"].append(i.address)
        if i.mnemonic.startswith("add") and i.op_str.rstrip().endswith("#2"):
            feats["add2"].append(i.address)
        if i.mnemonic.startswith("sub") and i.op_str.rstrip().endswith("#2"):
            feats["sub2"].append(i.address)
        if IMM1E.search(i.op_str):
            feats["imm1e"].append(i.address)
        if i.mnemonic == "bl":
            try:
                t = int(i.op_str.lstrip("#"), 16)
            except Exception:
                continue
            for name, addr in targets.items():
                if t == addr:
                    feats["calls"].setdefault(name, []).append(i.address)
    return feats


def main():
    data = load()
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    calls = bl_map(data)

    print("=" * 78)
    print("A. 全镜像含立即数 0x1e 的指令（按所属函数聚类）")
    print("=" * 78)
    hits = sweep(data, md)
    print("含 #0x1e 的指令共 %d 条" % len(hits))
    byfunc = {}
    for a, mn, ops in hits:
        s = find_func_start(data, a)
        byfunc.setdefault(s, []).append((a, mn, ops))
    print("分布在 %d 个函数里\n" % len(byfunc))

    interesting = []
    for s, hs in sorted(byfunc.items(), key=lambda kv: (kv[0] is None, kv[0])):
        if s is None:
            continue
        off = s - BASE
        # 把函数粗范围定到首个 pop{pc} 之后
        end = s + 0x200
        for i in range(0, 0x200, 4):
            w = word(data, s + i)
            if w is not None and (w & 0xFFFF8000) == 0xE8BD8000:
                end = s + i + 4
                break
        f = func_has(data, md, s, end, calls, TARGETS)
        has_ldrb = bool(f["ldrb"])
        has_40 = bool(f["cmp40"])
        if has_ldrb and (has_40 or f["calls"]):
            interesting.append((s, end, f, hs))
            tag = " ★候选"
        else:
            tag = ""
        if has_ldrb or f["calls"] or has_40:
            print("  0x%08X..0x%08X  #0x1e×%d  ldrb=%d strb=%d cmp#0x40=%d  %s%s"
                  % (s, end, len(hs), len(f["ldrb"]), len(f["strb"]), len(f["cmp40"]),
                     ",".join(f["calls"]) or "-", tag))

    print("\n" + "=" * 78)
    print("A2. 候选函数详情（有 0x1e + ldrb + (cmp 0x40 或 调封装)）")
    print("=" * 78)
    if not interesting:
        print("  （无）—— 没有任何函数同时具备「0x1e 立即数 + ldrb + 0x40 比较/绘制调用」")
    for s, end, f, hs in interesting:
        print("\n  --- 0x%08X..0x%08X ---" % (s, end))
        print("      #0x1e 位置: %s" % " ".join("0x%08X" % a for a, _, _ in hs))
        print("      ldrb: %s" % " ".join("0x%08X" % a for a in f["ldrb"][:8]))
        print("      cmp#0x40: %s" % " ".join("0x%08X" % a for a in f["cmp40"][:8]))
        print("      调封装: %s" % f["calls"])

    print("\n" + "=" * 78)
    print("B. 搜「解码表」字节序列（0x1E,0x1F,…,0x3F,0x20,0x21,… 或 0x3F,0x20,0x21,0x22）")
    print("=" * 78)
    pat1 = bytes(range(0x1E, 0x40)) + bytes(range(0x20, 0x60))
    pat2 = b"\x3f\x20\x21\x22"
    pat3 = bytes(range(0x1E, 0x40))
    for name, pat, need in (("分段表 0x1E..0x3F + 0x20..", pat1, 60),
                            ("过渡点 3F 20 21 22", pat2, 4),
                            ("纯 0x1E..0x3F", pat3, 34)):
        n, i, addrs = 0, data.find(pat), []
        while i >= 0 and n < 8:
            addrs.append(BASE + i)
            n += 1
            i = data.find(pat, i + 1)
        print("  %-28s 命中 %d 处 %s" % (name, n, " ".join("0x%08X" % a for a in addrs) or "-"))

    print("\n" + "=" * 78)
    print("C. 4 个封装 + draw_string 的直接调用方：前置窗口里有没有解码痕迹")
    print("=" * 78)
    for name, addr in TARGETS.items():
        sites = calls.get(addr, [])
        stat = {"win1e": [], "win40": [], "winldrb": []}
        for site in sites:
            lo = site - 0x60 * 4
            off = lo - BASE
            if off < 0:
                continue
            ins = list(md.disasm(data[off:off + 0x60 * 4], lo))
            for i in ins:
                if IMM1E.search(i.op_str):
                    stat["win1e"].append((site, i.address, i.mnemonic + " " + i.op_str))
                if i.mnemonic.startswith("cmp") and "#0x40" in i.op_str:
                    stat["win40"].append(site)
                if i.mnemonic == "ldrb":
                    stat["winldrb"].append(site)
        print("\n  %-22s 调用点 %3d 个：窗口内 #0x1e=%d  cmp#0x40=%d  ldrb=%d"
              % (name, len(sites), len(stat["win1e"]), len(set(stat["win40"])), len(set(stat["winldrb"]))))
        for site, a, txt in stat["win1e"][:10]:
            print("      调用点 0x%08X 的窗口里 0x%08X: %s" % (site, a, txt))


if __name__ == "__main__":
    main()
