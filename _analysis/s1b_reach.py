# -*- coding: utf-8 -*-
"""s1b_reach: static reachability of the presentation subsystem + RTTI check of sibling ctors."""
import struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read(); N = len(data)
ABI = (0x020D5114, 0x020D5124, 0x020D5134)
W = [int.from_bytes(data[k*4:k*4+4], "little") for k in range(N//4)]
def u32(a):
    return W[(a - BASE)//4] if BASE <= a < BASE + N - 3 else None
def blcallers(tgt):
    out = []
    for k, w in enumerate(W):
        if (w & 0x0E000000) != 0x0A000000:
            continue
        a = BASE + k * 4
        o = w & 0x00FFFFFF
        if o & 0x00800000:
            o -= 0x01000000
        if a + 8 + (o << 2) == tgt:
            out.append(a)
    return out
def wrefs(val):
    return [BASE + k * 4 for k, w in enumerate(W) if w == val]
def name_at(p):
    import re
    if not (BASE <= p < BASE + N):
        return None
    s = data[p-BASE:p-BASE+64]; e = s.find(b"\x00")
    if e > 0: s = s[:e]
    try: t = s.decode("ascii")
    except Exception: return None
    m = re.fullmatch(r"(\d{1,2})([A-Za-z_][A-Za-z0-9_]*)", t)
    return m.group(2) if (m and int(m.group(1)) == len(m.group(2))) else None
def vtable_typeinfo(ctor, n=14):
    """disassemble ctor head, find LDR literal -> str [rX]; report (vtableptr, typeinfo name)"""
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail = True
    lits = []
    for i in md.disasm(data[ctor-BASE:ctor-BASE+4*n], ctor):
        if i.mnemonic == "ldr" and "[pc," in i.op_str:
            try:
                tgt = i.address + 8 + int(i.op_str.split("#")[-1].rstrip("]"), 0)
            except Exception:
                continue
            v = u32(tgt)
            if v and BASE <= v < BASE + N:
                lits.append((i.address, v))
    out = []
    for a, v in lits:
        ti = u32(v - 4)
        out.append(("0x%08X" % v, ("0x%08X" % ti), name_at(u32(v) if False else (u32(v) or 0)) ))
    return lits
print("=== owner class methods (vtable group header 0x02A754A4, typeinfo=0) ===")
for m in (0x024F16D4, 0x024F21A0, 0x024F1790, 0x024F1B0C, 0x024F1CD4, 0x024F2104, 0x024F1780):
    print("  0x%08X  bl=%s  wref=%s" % (m, ["0x%08X" % x for x in blcallers(m)],
          ["0x%08X" % x for x in wrefs(m)]))
print()
print("=== presentation object extra methods ===")
for m in (0x02714F18, 0x02714F54, 0x02714E24, 0x02714FC0, 0x02714B74):
    print("  0x%08X  bl=%s  wref=%s" % (m, ["0x%08X" % x for x in blcallers(m)][:4],
          ["0x%08X" % x for x in wrefs(m)][:4]))
print()
print("=== sibling subsystem ctors: do their vtables carry typeinfo? (typeinfo slot at vt-4) ===")
sib = [0x251779C, 0x251A118, 0x2517910, 0x2547D34, 0x27A029C, 0x279D3CC, 0x2795EDC,
       0x02714B74, 0x2751F30, 0x2661D38, 0x25672F0, 0x2718610, 0x2624254, 0x2540520,
       0x2535D98, 0x2540A70]
for c in sib:
    lits = vtable_typeinfo(c)
    desc = []
    for a, v in lits:
        ti = u32(v - 4)
        nm = name_at(u32(ti) if ti else 0) if ti else None
        desc.append("vt=0x%08X ti=0x%08X%s" % (v, ti, (" name=%s" % nm) if nm else ""))
    print("  ctor 0x%08X -> %s" % (c, "; ".join(desc) if desc else "(no literal vtable install in first 14 ins)"))