# -*- coding: utf-8 -*-
"""3-level static caller trace (v4) with predecessor-return fallback for leaf/thunk starts."""
import json, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

BASE = 0x02000000
img = open("_analysis/p0_image.bin", "rb").read()
N = len(img)
words = struct.unpack_from("<%dI" % (N // 4), img, 0)
idx = json.load(open("_analysis/sa_poll_index.json"))
PRO = set(idx["prologues"])
BIT = open("_analysis/p5_bitmap.bin", "rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

def ex(a):
    i = (a - BASE) >> 2
    return bool(BIT[i >> 3] & (1 << (i & 7))) if 0 <= i < len(BIT) * 8 else False

def w32(a):
    o = a - BASE
    return words[o >> 2] if 0 <= o <= N - 4 else None

def is_ret(w):
    if w is None: return False
    if w == 0xE12FFF1E: return True
    if (w & 0x0FFF8000) == 0x08BD8000: return True
    if w == 0xE1A0F00E: return True
    return False

def reaches(p, site):
    if site < p: return False
    for ins in md.disasm(img[p - BASE: site - BASE + 4], p):
        if ins.address == site: return True
        if ins.address > site: return False
        if is_ret(w32(ins.address)): return False
    return False

def start_of(site, maxback=0x2000):
    """(address, how) of the enclosing function start."""
    if site in PRO:
        return site, "prologue"
    a = site
    while a - 4 >= BASE and (site - (a - 4)) <= maxback:
        a -= 4
        if a in PRO and reaches(a, site):
            return a, "prologue"
    a = site
    while site - a <= 0x200:
        if a - 4 >= BASE and is_ret(w32(a - 4)) and reaches(a, site):
            return a, "after-return"
        if a - 4 < BASE: break
        a -= 4
    return None, "unresolved"

def txt(a):
    w = w32(a)
    if w is None: return "?"
    for ins in md.disasm(struct.pack("<I", w), a):
        return "%s %s" % (ins.mnemonic, ins.op_str)
    return "?"

BR = {}
for s, t, k, c in idx["branches"]:
    BR.setdefault(t, []).append({"site": s, "kind": k, "cond": c, "ex": ex(s)})

CACHE = {}
def groups(target):
    if target in CACHE: return CACHE[target]
    g = {}
    for r in BR.get(target, []):
        fs, how = start_of(r["site"])
        d = dict(r); d["how"] = how
        g.setdefault(fs, []).append(d)
    CACHE[target] = g
    return g

OUT = []
def say(s=""):
    OUT.append(s); print(s)

def dump_direct(t):
    g = groups(t)
    total = sum(len(v) for v in g.values())
    say()
    say("== %08X  %s" % (t, txt(t)))
    say("   %d call site(s) in %d containing function(s)" % (total, len(g)))
    for fs, rows in sorted(g.items(), key=lambda kv: (kv[0] is None, kv[0] or 0)):
        say("   [fn %s] %s" % (("%08X" % fs) if fs else "UNRESOLVED", txt(fs) if fs else ""))
        for r in rows[:20]:
            say("      site %08X  %-3s cond=%X exec=%d  container=%s" %
                (r["site"], r["kind"], r["cond"], 1 if r["ex"] else 0, r["how"]))
        if len(rows) > 20:
            say("      ... %d more" % (len(rows) - 20))

say("#" * 78)
say("# A. direct callers of the four API addresses")
say("#" * 78)
for t in (0x02703F98, 0x02704028, 0x02704038, 0x02704044):
    dump_direct(t)

def tree(root, maxlvl=3, label=""):
    say()
    say("=" * 78)
    say("== upward tree: %08X  %s   (%s)" % (root, txt(root), label))
    say("=" * 78)
    seen = {root}
    frontier = [(root, 1)]
    while frontier:
        nxt = []
        for node, lvl in frontier:
            g = groups(node)
            total = sum(len(v) for v in g.values())
            pad = "   " * (lvl - 1)
            if total == 0:
                say("%sL%d %08X %-28s <<< NO STATIC CALLER (indirect/table/entry)" % (pad, lvl, node, txt(node)))
                continue
            say("%sL%d %08X %-28s called from %d fn / %d site(s)" % (pad, lvl, node, txt(node), len(g), total))
            for fs, rows in sorted(g.items(), key=lambda kv: (kv[0] is None, kv[0] or 0)):
                say("%s   <- %-9s %-28s at %s" % (pad, ("%08X" % fs) if fs else "UNRESOLVED",
                    txt(fs) if fs else "", ", ".join("%08X%s" % (r["site"], "*" if r["ex"] else "") for r in rows[:8]) +
                    (" ..." if len(rows) > 8 else "")))
                if fs and fs not in seen and lvl < maxlvl:
                    seen.add(fs); nxt.append((fs, lvl + 1))
        frontier = nxt
        if not frontier:
            say("%s(no further expansion)" % ("   " * (maxlvl - 1)))

tree(0x02703F98, 3, "submit / issue")
tree(0x02704028, 3, "thunk r1=0 -> 3F98")
tree(0x02704038, 3, "release / cancel")

open("_analysis/sa_poll_chain2.txt", "w", encoding="utf-8").write("\n".join(OUT))
print("\nwritten _analysis/sa_poll_chain2.txt")
