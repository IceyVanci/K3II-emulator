# -*- coding: utf-8 -*-
"""M25 步骤 1（静态）：把「固件文本绘制」的触发链从 4 个 draw_string 调用点向上走 3 层。

做五件事：
  A. 全镜像 BL/BLX 调用图（字级扫描，不是反汇编，不会漏/跑偏）；
  B. 反汇编 4 个封装函数体，给出起始/结束地址；
  C. 4 个封装的调用者树：1/2/3 层，逐层给出「BL 次数」与「调用者个数」；
  D. 每个调用点做窗口内轻量 def-use，找：
       * 常量字符串指针（字面量落在文本块 0x02E38F53-0x02E50217，
         该处字节满足解码规则 c = b + 0x1E 为可打印 ASCII、0x00 结尾）
       * 印刷体格式串（调用点前窗口里 bl/blx 到 sprintf 类函数时 r1 的常量串）
       * 常量坐标（r1=y、r2=x 的最后定义是否小立即数）
  E. 按「看起来像什么界面」给候选排序（关键词分级）。

只读镜像，零补丁；不改 k3ii/、tests/、docs/。
用法：
    python _analysis/m25_draw_callers.py             # 全部
    python _analysis/m25_draw_callers.py --tree      # 只打调用者树
    python _analysis/m25_draw_callers.py --cand      # 只打字符串候选
"""
import sys, os, re, array, struct, collections

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

HERE = os.path.dirname(os.path.abspath(__file__))
IMG_PATH = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
IMG = open(IMG_PATH, "rb").read()
WORDS = array.array("I")
WORDS.frombytes(IMG)

DRAW_STRING = 0x0282AC54
GLYPH_BLIT = 0x0282A940
PRESENT_A = 0x026FEB30
PRESENT_B = 0x026FEBAC
TEXT_LO, TEXT_HI = 0x02E38F53, 0x02E50217
ENC_ADD = 0x1E

WRAPPERS = [
    ("W0", 0x025C9744, 0x025C97BC),
    ("W1", 0x0269F430, 0x0269F4DC),
    ("W2", 0x0283EDF4, 0x0283EE6C),
    ("W3", 0x02862880, 0x02862900),
]

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail = False
md.skipdata = True


# ----------------------------------------------------------------- 基础工具
def u32(addr):
    off = addr - BASE
    if off < 0 or off + 4 > len(IMG):
        return None
    return WORDS[off >> 2]


def in_img(addr):
    return BASE <= addr < BASE + len(IMG)


def text_decode(addr, limit=64):
    off = addr - BASE
    if off < 0 or off >= len(IMG):
        return None
    out = []
    for i in range(limit):
        if off + i >= len(IMG):
            return None
        b = IMG[off + i]
        if b == 0:
            return None if not out else "".join(out)
        c = (b + ENC_ADD) & 0xFF
        if not (0x20 <= c < 0x7F):
            return None
        out.append(chr(c))
    return None


def ascii_decode(addr, limit=64):
    off = addr - BASE
    if off < 0 or off >= len(IMG):
        return None
    out = []
    for i in range(limit):
        if off + i >= len(IMG):
            return None
        b = IMG[off + i]
        if b == 0:
            return None if not out else "".join(out)
        if not (0x20 <= b < 0x7F):
            return None
        out.append(chr(b))
    return None


def decode_any(addr):
    if TEXT_LO <= addr <= TEXT_HI:
        t = text_decode(addr)
        if t:
            return t, "enc"
        t = ascii_decode(addr)
        return (t, "ascii") if t else (None, None)
    t = ascii_decode(addr)
    if t:
        return t, "ascii"
    t = text_decode(addr)
    return (t, "enc") if t else (None, None)


# ------------------------------------------------------- 函数边界（字级启发）
def is_push_any(w):
    return w is not None and (w & 0x0FFF0000) == 0x092D0000


def is_push_lr(w):
    return w is not None and (w & 0x0FFF4000) == 0x092D4000


def is_pop_any(w):
    return w is not None and (w & 0x0FFF0000) == 0x08BD0000


def is_pop_pc(w):
    return w is not None and (w & 0x0FFF8000) == 0x08BD8000


def is_pop_lr(w):
    return w is not None and (w & 0x0FFF4000) == 0x08BD4000


def is_bx_lr(w):
    return w == 0xE12FFF1E


def is_bx_reg(w):
    return w is not None and (w & 0x0FFFFFF0) == 0x012FFF10


def is_b_uncond(w):
    """无条件 B：cond=AL(1110) | 101 | imm24  -> w>>24 == 0xEA。"""
    return w is not None and (w >> 24) == 0xEA


def func_start(addr, maxback=0x2000):
    a = addr - 4
    lo = max(BASE, addr - maxback)
    while a >= lo:
        w = u32(a)
        if is_push_lr(w):
            return a, "push{lr}"
        if is_pop_pc(w) or is_bx_lr(w):
            return a + 4, "紧邻上一函数尾部"
        a -= 4
    return None, "未找到(0x%X 内无 push{lr})" % maxback


def func_end(start, limit=0x2000):
    """从起点向下：pop{...,pc} 收尾；pop{...,lr} 后接 b/bx lr 视为尾调用收尾。"""
    depth = 0
    addr = start
    while addr < start + limit and addr < BASE + len(IMG):
        w = u32(addr)
        if is_pop_pc(w):
            return addr + 4
        if is_pop_lr(w):
            nxt = u32(addr + 4)
            if nxt is not None and (is_b_uncond(nxt) or is_bx_lr(nxt) or is_bx_reg(nxt)):
                return addr + 8 if is_b_uncond(nxt) else addr + 4
            return addr + 4
        if is_push_any(w):
            depth += 1
        elif is_pop_any(w):
            depth -= 1
        elif (is_bx_lr(w) or is_bx_reg(w)) and depth <= 0:
            return addr + 4
        addr += 4
    return start + limit


def dis_range(start, end):
    off = start - BASE
    code = IMG[off:off + max(0, end - start)]
    return list(md.disasm(code, start))


# ------------------------------------------------------------- 调用图（字级）
def build_callgraph():
    cg = collections.defaultdict(list)
    for i in range(len(WORDS)):
        w = WORDS[i]
        cond = w >> 28
        if cond == 0xF:
            if ((w >> 25) & 0x7F) == 0x7F and ((w >> 24) & 1) == 1:
                imm = w & 0xFFFFFF
                if imm & 0x800000:
                    imm -= 0x1000000
                tgt = (BASE + i * 4 + 8 + imm * 4 + (((w >> 24) & 1) << 1)) & 0xFFFFFFFF
                cg[tgt].append((BASE + i * 4, "BLX"))
            continue
        if ((w >> 24) & 0xF) != 0xB:
            continue
        imm = w & 0xFFFFFF
        if imm & 0x800000:
            imm -= 0x1000000
        tgt = (BASE + i * 4 + 8 + imm * 4) & 0xFFFFFFFF
        cg[tgt].append((BASE + i * 4, "BL"))
    return cg


def literal_sites(target, limit=8):
    pat = struct.pack("<I", target)
    out = []
    i = IMG.find(pat)
    while i >= 0 and len(out) < limit:
        out.append(BASE + i)
        i = IMG.find(pat, i + 1)
    return out


# ---------------------------------------------- 窗口内轻量 def-use（找常量串）
REGS = {"sp": 13, "lr": 14, "pc": 15, "sb": 9, "sl": 10, "fp": 11, "ip": 12}
WRITE_FIRST = {
    "mov", "movs", "movw", "movt", "add", "adds", "sub", "subs", "rsb", "and",
    "orr", "eor", "bic", "mvn", "lsl", "lsr", "asr", "ror", "mul", "mla",
    "uxtb", "uxth", "sxtb", "sxth", "rev", "rev16", "clz", "smulbb",
}


def reg_no(tok):
    tok = tok.strip()
    if tok in REGS:
        return REGS[tok]
    if tok.startswith("r") and tok[1:].isdigit():
        v = int(tok[1:])
        return v if 0 <= v <= 15 else None
    return None


def split_ops(op_str):
    out, depth, cur = [], 0, ""
    for ch in op_str:
        if ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def parse_imm(tok):
    tok = tok.strip()
    if not tok.startswith("#"):
        return None
    try:
        return int(tok[1:], 0)
    except ValueError:
        return None


def parse_mem(tok):
    m = re.fullmatch(r"\[(\w+)(?:,\s*#(-?0x[0-9a-fA-F]+|-?\d+))?\]!?", tok.strip())
    if not m:
        return None
    base = reg_no(m.group(1))
    if base is None:
        return None
    return base, (int(m.group(2), 0) if m.group(2) else 0)


def reglist(tok):
    m = re.fullmatch(r"\{(.*)\}", tok.strip())
    if not m:
        return []
    out = []
    for part in m.group(1).split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            ra, rb = reg_no(a), reg_no(b)
            if ra is not None and rb is not None:
                out.extend(range(ra, rb + 1))
        else:
            r = reg_no(part)
            if r is not None:
                out.append(r)
    return out


class Val:
    __slots__ = ("v", "tag", "ins")

    def __init__(self, v, tag, ins):
        self.v, self.tag, self.ins = v & 0xFFFFFFFF, tag, ins

    def __str__(self):
        return "0x%08X[%s@0x%08X]" % (self.v, self.tag, self.ins)


def window_scan(site, func_s, max_ins=100):
    """解释 [lo, site) 的指令，返回：
       cands=[(addr, Val, reg, text, enc)]  r1/r2/r3 最后定义  stackstores  printf 格式串"""
    lo = max(site - max_ins * 4, func_s or (site - max_ins * 4))
    insns = dis_range(lo, site)
    if len(insns) > max_ins:
        insns = insns[-max_ins:]
    known, cands, stack = {}, [], []
    fmt = []                      # (call_ins, callee, reg, addr, text)
    for ins in insns:
        m = ins.mnemonic
        if m.startswith("."):
            continue
        ops = split_ops(ins.op_str)
        dest = None
        if ops:
            d = reg_no(ops[0])
            if d is not None and (m in WRITE_FIRST or m.startswith("ldr") or m in ("adr",)):
                dest = d
        if m in ("bl", "blx"):
            # 记录 printf 类调用的寄存器实参（用作「被格式化的常量串」证据）
            tgt = None
            if ops:
                t = ops[0].strip()
                if t.startswith("#"):
                    try:
                        tgt = int(t[1:], 0) & 0xFFFFFFFF
                    except ValueError:
                        tgt = None
            for r in (1, 0, 2):
                val = known.get(r)
                if val is not None and in_img(val.v):
                    txt, enc = decode_any(val.v)
                    if txt:
                        fmt.append((ins.address, tgt, r, val.v, txt, enc, val))
            known.pop(14, None)
            continue
        handled = False
        if m in ("mov", "movs") and len(ops) == 2:
            imm = parse_imm(ops[1])
            if imm is not None:
                known[dest] = Val(imm, "imm", ins.address)
                handled = True
            else:
                s = reg_no(ops[1])
                if s is not None and s in known:
                    known[dest] = Val(known[s].v, known[s].tag + ">mov", ins.address)
                    handled = True
        elif m in ("movw", "movt") and len(ops) == 2:
            imm = parse_imm(ops[1])
            if imm is not None:
                if m == "movw":
                    known[dest] = Val(imm, "movw", ins.address)
                else:
                    prev = known.get(dest)
                    if prev is not None:
                        known[dest] = Val((prev.v & 0xFFFF) | ((imm & 0xFFFF) << 16),
                                          "movw|movt", ins.address)
                handled = True
        elif m in ("add", "sub") and len(ops) >= 3:
            base = reg_no(ops[1])
            imm = parse_imm(ops[2])
            if base == 15 and imm is not None:
                pcv = ins.address + 8 + (imm if m == "add" else -imm)
                known[dest] = Val(pcv, "pcadd", ins.address)
                handled = True
            elif base is not None and imm is not None and base in known:
                v = known[base].v + (imm if m == "add" else -imm)
                known[dest] = Val(v, known[base].tag + ">alu", ins.address)
                handled = True
            else:
                r2 = reg_no(ops[2]) if len(ops) >= 3 else None
                if base is not None and r2 is not None and base in known and r2 in known:
                    v = known[base].v + (known[r2].v if m == "add" else -known[r2].v)
                    known[dest] = Val(v, "regalu", ins.address)
                    handled = True
        elif m.startswith("ldr") and len(ops) == 2:
            mem = parse_mem(ops[1])
            if mem is not None:
                b, off = mem
                if b == 15:
                    lit = (ins.address + 8 + off) & ~3
                    wv = u32(lit)
                    if wv is not None:
                        known[dest] = Val(wv, "lit", ins.address)
                        handled = True
                elif b in known and in_img(known[b].v + off):
                    wv = u32(known[b].v + off)
                    if wv is not None:
                        known[dest] = Val(wv, "deref", ins.address)
                        handled = True
        elif m in ("pop",) and ops and ops[0].startswith("{"):
            for r in reglist(ops[0]):
                known.pop(r, None)
            continue
        if dest is not None and not handled:
            known.pop(dest, None)
        if m.startswith("str") and len(ops) == 2:
            mem = parse_mem(ops[1])
            src = reg_no(ops[0])
            if mem is not None and src is not None and src in known:
                stack.append((mem[1], known[src]))
    for reg, val in sorted(known.items()):
        if reg == 15 or not in_img(val.v):
            continue
        txt, enc = decode_any(val.v)
        if txt:
            cands.append((val.v, val, reg, txt, enc))
    return cands, known.get(1), known.get(2), known.get(3), stack, fmt


# --------------------------------------------------- 界面关键词分级（推断用）
KW_WARN = ("WARNING", "ERROR", "CAUTION", "DANGER", "FAIL", "ATTENTION",
           "CANNOT", "RETRY", "LOW", "PROTECTED", "NO CARD", "FULL")
KW_MENU = ("MENU", "SET", "SELECT", "OK", "CANCEL", "YES", "NO", "CHANGE",
           "FORMAT", "RESET", "MODE", "WHITE BALANCE", "SHARPNESS", "SATURATION",
           "CONTRAST", "IMAGE", "QUALITY", "SIZE", "ISO", "FLASH", "AF", "MF",
           "FOCUS", "DRIVE", "METERING", "BRACKET", "HDR", "PIXEL", "SHIFT",
           "CUSTOM", "LANGUAGE", "DATE", "TIME", "BEEP", "SAVE", "DELETE",
           "PROTECT", "COPY", "CARD", "BATTERY", "ZOOM", "PREVIEW", "LIVE",
           "PLAY", "INFO", "DISP", "LEVEL", "GRID")
KW_BOOT = ("PENTAX", "VERSION", "BOOT", "UPDAT", "SYSTEM", "CHARG", "DSP",
           "FIRMWARE")


def ui_guess(text):
    up = text.upper()
    for k in KW_WARN:
        if k in up:
            return "A 警告/错误提示", 3
    for k in KW_MENU:
        if k in up:
            return "B 菜单/设置项/按键提示", 2
    for k in KW_BOOT:
        if k in up:
            return "C 启动/维护提示", 2
    return "D 通用/未定", 1


def func_string_refs(start, end, limit=3):
    """函数体里所有 pc 相对字符串引用（给节点身份提示）。"""
    out = []
    for ins in dis_range(start, min(end, start + 0x1800)):
        if ins.mnemonic.startswith("."):
            continue
        ops = split_ops(ins.op_str)
        if ins.mnemonic in ("add", "sub") and len(ops) >= 3 and reg_no(ops[1]) == 15:
            imm = parse_imm(ops[2])
            if imm is None:
                continue
            tgt = ins.address + 8 + (imm if ins.mnemonic == "add" else -imm)
            txt, enc = decode_any(tgt)
            if txt:
                out.append((tgt, txt, ins.address))
        elif ins.mnemonic.startswith("ldr") and len(ops) == 2:
            mem = parse_mem(ops[1])
            if mem and mem[0] == 15:
                wv = u32((ins.address + 8 + mem[1]) & ~3)
                if wv is not None and in_img(wv):
                    txt, enc = decode_any(wv)
                    if txt:
                        out.append((wv, txt, ins.address))
        if len(out) >= limit:
            break
    return out[:limit]


def collect_tree(cg, depth=3):
    """返回 (nodes, sites)：3 层内的全部函数起点集合 + 全部 L1 调用点。"""
    nodes, sites = set(), set()
    for name, ws, site in WRAPPERS:
        for a, kind in cg.get(ws, []):
            sites.add(a)
        frontier = {ws}
        for layer in range(depth):
            nxt = set()
            for f in frontier:
                for a, kind in cg.get(f, []):
                    fs, _ = func_start(a)
                    if fs is not None:
                        nxt.add(fs)
            nodes |= nxt
            frontier = nxt
    return nodes, sites


# --------------------------------------------------------------- 主流程
def main():
    want_tree = "--cand" not in sys.argv
    want_cand = "--tree" not in sys.argv

    print("镜像 %s  %d B  @0x%08X..0x%08X" % (os.path.basename(IMG_PATH), len(IMG),
                                              BASE, BASE + len(IMG)))
    print("文本块 0x%08X..0x%08X（编码 c=b+0x1E）；draw_string 0x%08X" %
          (TEXT_LO, TEXT_HI, DRAW_STRING))

    cg = build_callgraph()
    print("调用图：%d 个不同目标，%d 条 BL/BLX 边"
          % (len(cg), sum(len(v) for v in cg.values())))

    # ---------- B. 4 个封装函数体 ----------
    print("\n" + "=" * 78)
    print("B. 4 个封装：函数体反汇编（起始/结束地址）")
    print("=" * 78)
    winfo = {}
    for name, ws, site in WRAPPERS:
        e = func_end(ws)
        ins = dis_range(ws, e)
        winfo[name] = (ws, e, ins, site)
        print("\n--- %s 封装 0x%08X..0x%08X（%d 条指令）draw_string 调用点 0x%08X ---"
              % (name, ws, e, len(ins), site))
        for i in ins:
            mark = "   <<< BL draw_string" if i.address == site else ""
            print("  0x%08X  %-8s %s%s" % (i.address, i.mnemonic, i.op_str, mark))
        print("  体内 bl 目标：%s"
              % " ".join(i.op_str for i in ins if i.mnemonic in ("bl", "blx")))

    # ---------- C. 调用者树 ----------
    if want_tree:
        print("\n" + "=" * 78)
        print("C. 调用者树（第 1/2/3 层；数字=BL 次数）")
        print("=" * 78)
        nodes = set()
        edges2 = edges3 = 0
        for name, ws, site in WRAPPERS:
            lvl1 = cg.get(ws, [])
            by1 = collections.defaultdict(list)
            for a, kind in lvl1:
                fs, _ = func_start(a)
                by1[fs].append(a)
            print("\n%s 0x%08X  <-第1层 %d 条 BL / %d 个函数"
                  % (name, ws, len(lvl1), len(by1)))
            for fs, sites in sorted(by1.items(), key=lambda kv: -len(kv[1])):
                nodes.add(fs)
                n_in = len(cg.get(fs, []))
                lits = literal_sites(fs)
                fe = func_end(fs) if fs else None
                refs = func_string_refs(fs, fe) if fs and fe else []
                hint = ("；串线索 " + " / ".join(repr(t[1]) for t in refs)) if refs else ""
                print("   0x%08X: 本函数内 %d 条 BL->%s；被 BL %d 次；字面量 %d 处%s"
                      % (fs, len(sites), name, n_in, len(lits), hint))
                print("        调用点：%s" % " ".join("0x%08X" % a for a in sites[:8])
                      + (" ...共 %d" % len(sites) if len(sites) > 8 else ""))
                lvl2 = cg.get(fs, [])
                by2 = collections.defaultdict(list)
                for a, kind in lvl2:
                    f2, _ = func_start(a)
                    by2[f2].append(a)
                edges2 += len(by2)
                shown = 0
                for f2, s2 in sorted(by2.items(), key=lambda kv: -len(kv[1])):
                    nodes.add(f2)
                    if shown < 10:
                        n3 = len(cg.get(f2, []))
                        lits3 = literal_sites(f2) if n3 == 0 else []
                        print("      L2: 0x%08X  BL %d 次->上；自身被 BL %d 次%s"
                              % (f2, len(s2), n3,
                                 "；0 个 BL 调用者，地址字面量 %d 处 %s"
                                 % (len(lits3), " ".join("0x%08X" % x for x in lits3[:3]))
                                 if n3 == 0 else ""))
                    shown += 1
                    by3 = collections.defaultdict(int)
                    for a, kind in cg.get(f2, []):
                        f3, _ = func_start(a)
                        by3[f3] += 1
                    edges3 += len(by3)
                    for f3 in by3:
                        nodes.add(f3)
                    if shown <= 4 and by3:
                        top = sorted(by3.items(), key=lambda kv: -kv[1])[:5]
                        print("          L3: " + " ".join("0x%08X(x%d)" % kv for kv in top)
                              + (" ...共 %d 个" % len(by3) if len(by3) > 5 else ""))
                if len(by2) > 10:
                    print("      ... 另 %d 个 L2 函数" % (len(by2) - 10))
        print("\n树规模：节点(去重) %d 个；L2 边 %d 条；L3 边 %d 条"
              % (len(nodes), edges2, edges3))

    # ---------- D/E. 常量字符串 + 常量坐标 ----------
    if want_cand:
        print("\n" + "=" * 78)
        print("D. 258 个调用点的常量串 / 格式串 / 常量坐标")
        print("=" * 78)
        rows, n_sites = [], 0
        fmt_rows = []
        for name, ws, site in WRAPPERS:
            for a, kind in sorted(cg.get(ws, [])):
                n_sites += 1
                fs, _ = func_start(a)
                cands, r1, r2, r3, stack, fmts = window_scan(a, fs)
                tier = {}
                if r3 is not None:
                    for c in cands:
                        if c[0] == r3.v:
                            tier[c[0]] = "T1-arg3"
                for off, val in stack:
                    for c in cands:
                        if c[0] == val.v:
                            tier.setdefault(c[0], "T2-stack")
                for c in cands:
                    tier.setdefault(c[0], "T3-window")
                for c in cands:
                    rows.append((name, a, fs, tier[c[0]], c[0], c[3], c[4], r1, r2, c[1], c[2]))
                for (ci, tgt, reg, addr, txt, enc, val) in fmts:
                    fmt_rows.append((name, a, fs, ci, tgt, reg, addr, txt, enc, r1, r2))
        print("已扫描调用点 %d 个；命中常量串 %d 条；格式串 %d 条"
              % (n_sites, len(rows), len(fmt_rows)))
        print("   分级分布：%s" % dict(sorted(collections.Counter(r[3] for r in rows).items())))
        inblk = sum(1 for r in rows if TEXT_LO <= r[4] <= TEXT_HI)
        print("   编码分布：%s ；落在编码文本块 0x%08X..0x%08X 内的引用 **%d 条**"
              % (dict(collections.Counter(r[6] for r in rows)), TEXT_LO, TEXT_HI, inblk))

        agg = collections.defaultdict(list)
        for r in rows:
            agg[(r[4], r[5])].append(r)
        print("\n按字符串去重：%d 条不同串" % len(agg))
        ranked = []
        for (addr, text), rs in agg.items():
            cat, sc = ui_guess(text)
            tiers = collections.Counter(r[3] for r in rs)
            wraps = collections.Counter(r[0] for r in rs)
            score = sc * 100 + tiers.get("T1-arg3", 0) * 10 + tiers.get("T2-stack", 0) * 5 + len(rs)
            ranked.append((-score, addr, text, cat, tiers, wraps, rs))
        ranked.sort()
        print("\n%-11s %-34s %-5s %-14s %-12s %s"
              % ("地址", "解码文字", "次数", "分级", "封装", "界面猜测"))
        print("-" * 112)
        for neg, addr, text, cat, tiers, wraps, rs in ranked:
            print("0x%08X  %-34s %-5d %-14s %-12s %s"
                  % (addr, text[:34], len(rs),
                     ",".join("%s=%d" % kv for kv in sorted(tiers.items())),
                     "/".join("%s x%d" % kv for kv in sorted(wraps.items())), cat))
            for r in rs[:3]:
                (name, a, fs, tier, _ad, _t, enc, y, x, val, reg) = r
                print("        调用点 0x%08X in 0x%08X %-10s 产生 %-28s y=%s x=%s"
                      % (a, fs, tier, "r%d<-%s" % (reg, val),
                         ("%d" % y.v) if y and y.v < 0x1000 else ("?" if not y else "0x%X" % y.v),
                         ("%d" % x.v) if x and x.v < 0x1000 else ("?" if not x else "0x%X" % x.v)))
            if len(rs) > 3:
                print("        另 %d 个调用点" % (len(rs) - 3))

        print("\n按界面猜测分组（次数=引用该串的调用点数）：")
        grp = collections.Counter()
        for neg, addr, text, cat, tiers, wraps, rs in ranked:
            grp[cat] += len(rs)
        for cat, n in sorted(grp.items()):
            print("   %-26s %d" % (cat, n))

        # 格式串（sprintf 类）—— 说明「画的是格式化缓冲区」
        print("\n格式串（调用点前窗口内 bl/blx 时 r1/r0/r2 指向的常量串）：%d 条" % len(fmt_rows))
        fagg = collections.defaultdict(list)
        for r in fmt_rows:
            fagg[(r[6], r[7])].append(r)
        for (addr, txt), rs in sorted(fagg.items(), key=lambda kv: -len(kv[1]))[:40]:
            cat, _ = ui_guess(txt)
            print("   0x%08X  %-30s x%-3d %s" % (addr, txt[:30], len(rs), cat))

        print("\n常量坐标（窗口内 r1=y / r2=x 最后定义，只统计 <0x1000 的）：")
        cy, cx = collections.Counter(), collections.Counter()
        for r in rows:
            if r[7] and r[7].v < 0x1000:
                cy[r[7].v] += 1
            if r[8] and r[8].v < 0x1000:
                cx[r[8].v] += 1
        print("   y: %s" % dict(sorted(cy.items())))
        print("   x: %s" % dict(sorted(cx.items())))


if __name__ == "__main__":
    main()
