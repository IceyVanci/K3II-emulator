# -*- coding: utf-8 -*-
"""3-level caller chain for 0x02703F98 / 0x02704044 / 0x02704038 + literal pointer scan."""
import json, struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

BASE = 0x02000000
img = open("_analysis/p0_image.bin", "rb").read()
N = len(img)
words = struct.unpack_from("<%dI" % (N // 4), img, 0)
idx = json.load(open("_analysis/sa_poll_index.json"))
BR = [(s, t, k, c) for s, t, k, c in idx["branches"]]
PRO = set(idx["prologues"])
BIT = open("_analysis/p5_bitmap.bin", "rb").read()

def ex(a):
    i = (a - BASE) >> 2
    if i < 0 or i >= len(BIT) * 8: return False
    return bool(BIT[i >> 3] & (1 << (i & 7)))

def w32(a):
    o = a - BASE
    return words[o >> 2] if 0 <= o <= N - 4 else None

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

by_target = {}
for s, t, k, c in BR:
    by_target.setdefault(t, []).append((s, k, c))

def is_term(w):
    if w is None: return False
    if w == 0xE12FFF1E: return True                       # bx lr
    if (w & 0x0FFF8000) == 0x08BD8000: return True        # pop {..,pc}
    if (w & 0x0F000000) == 0x0A000000: return True        # b
    if w == 0xE1A0F00E: return True                       # mov pc,lr
    return False

def clean_to(p, site, back_ok=True):
    """Linear sweep p..site; site must land on an instruction boundary and no
    terminator may appear strictly before site."""
    if site < p: return False
    code = img[p - BASE: site - BASE + 4]
    n_ins = 0
    for ins in md.disasm(code, p):
        if ins.address + ins.size > site:
            return False
        if ins.address == site:
            return n_ins >= 0
        w = w32(ins.address)
        if is_term(w):
            return False
        n_ins += 1
        if n_ins > 400: return False
    return False

def func_start(site, maxback=0x900):
    if site in PRO:
        return site, "prologue"
    a = site
    while a - 4 >= BASE and site - (a - 4) <= maxback:
        a -= 4
        if a in PRO and clean_to(a, site):
            return a, "prologue"
    # predecessor-terminator fallback
    for p in range(site, max(BASE, site - maxback), -4):
        if p == site:
            continue
        if is_term(w32(p - 4)) and clean_to(p, site):
            return p, "after-terminator"
    return None, "unknown"

def containing(site):
    """Return the function that syntactically contains 'site'."""
    if site in PRO:
        return site, "is-prologue"
    s, how = func_start(site)
    return s, how

def describe(a):
    w = w32(a)
    for ins in md.disasm(struct.pack("<I", w), a):
        return "%s %s" % (ins.mnemonic, ins.op_str)
    return "?"

def callers_of(target, limit=40):
    out = []
    for s, k, c in by_target.get(target, []):
        # confirm the site is a plausible instruction boundary
        ok = False
        for p in (s - 4, s - 8, s - 12, s):
            pass
        # quick check: decode 2 words back and see if we land on s
        plausible = False
        for back in (4, 8, 12, 16, 20, 24, 28, 32):
            p = s - back
            if p < BASE: break
            for ins in md.disasm(img[p - BASE: s - BASE + 4], p):
                if ins.address == s:
                    plausible = True
                    break
                if ins.address > s:
                    break
            if plausible: break
        fs, how = containing(s)
        out.append({"site": s, "kind": k, "cond": c, "insn": describe(s),
                    "ex": ex(s), "plausible": plausible,
                    "func": fs, "how": how,
                    "mid": (fs is not None and fs != s),
                    "off": (s - fs) if fs is not None else None})
    out.sort(key=lambda r: r["site"])
    return out

def dump(tag, rows, indent="  "):
    print("%s%s  (%d site%s)" % (indent, tag, len(rows), "" if len(rows) == 1 else "s"))
    for r in rows:
        mid = ""
        if r["mid"]:
            mid = "  [mid +0x%X of %08X]" % (r["off"], r["func"])
        elif r["func"] is None:
            mid = "  [container UNKNOWN]"
        print("%s  %08X %-3s cond=%X  %-28s exec=%d  %s%s" % (
            indent, r["site"], r["kind"], r["cond"], r["insn"],
            1 if r["ex"] else 0, "plaus" if r["plausible"] else "SUSPECT", mid))

TARGETS = [0x02703F98, 0x02704044, 0x02704038, 0x02704028]

print("#" * 78)
print("# direct callers")
print("#" * 78)
for t in TARGETS:
    print()
    print("== target %08X  (%s)" % (t, describe(t)))
    rows = callers_of(t)
    dump("callers", rows)

print()
print("#" * 78)
print("# level-2 / level-3 expansion")
print("#" * 78)
seen = set(TARGETS)
frontier = []
for t in TARGETS:
    for r in callers_of(t):
        if r["func"] and r["func"] not in seen:
            if r["func"] != t:
                frontier.append((r["func"], 1))
frontier = list(dict.fromkeys(frontier))
for lvl in (1, 2, 3):
    nxt = []
    for f, _ in frontier:
        if f in seen: continue
        seen.add(f)
        print()
        print("== L%d function %08X  (%s)" % (lvl, f, describe(f)))
        rows = callers_of(f)
        dump("callers", rows)
        for r in rows:
            if r["func"] and r["func"] not in seen:
                nxt.append((r["func"], lvl + 1))
    frontier = list(dict.fromkeys(nxt))
    if not frontier:
        print()
        print("-- frontier empty after level %d --" % lvl)
        break
