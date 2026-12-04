# -*- coding: utf-8 -*-
"""s1_vt: enumerate GCC typeinfo objects + vtable groups in the 0x020D0000..0x020D5300 RTTI block."""
import struct, re, sys, json
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read(); N = len(data)
def u32(a):
    if a < BASE or a + 4 > BASE + N: return None
    return struct.unpack_from("<I", data, a-BASE)[0]

VTBL_CLASS = 0x020D5114
VTBL_SI    = 0x020D5124
VTBL_VMI   = 0x020D5134

def parse_blob(start, end):
    out = {}; i = start-BASE; j = end-BASE
    blob = data[i:j]; pos = 0
    while pos < len(blob):
        m = re.match(rb"([0-9]{1,3})([A-Za-z][A-Za-z0-9_]*)", blob[pos:])
        if m and int(m.group(1)) == len(m.group(2)):
            out[BASE+i+pos] = m.group(2).decode()
            pos += m.end()
            while pos < len(blob) and blob[pos] == 0: pos += 1
        else:
            pos += 1
    return out
NAMES = parse_blob(0x020D1000, 0x020D2A00)
def name_of_typeinfo(ti):
    return NAMES.get(u32(ti+4) or 0)

def enumerate_typeinfo():
    """typeinfo objects: word0 in {VTBL_*} and word1 is a name in NAMES"""
    out = []
    a = 0x020D0400
    while a < 0x020D5300:
        w0 = u32(a)
        if w0 in (VTBL_CLASS, VTBL_SI, VTBL_VMI):
            nm = name_of_typeinfo(a)
            if nm:
                out.append((a, w0, nm))
        a += 4
    return out

def vtable_groups():
    """find [0][typeinfo] pairs -> vtable start"""
    out = {}
    a = 0x020D2E00
    while a < 0x020D5300:
        if u32(a) in (0, 0xFFFFFFFC, 0xFFFFFFF8, 0xFFFFFFF4, 0xFFFFFFF0, 0xFFFFFFEC):
            ti = u32(a+4) or 0
            nm = name_of_typeinfo(ti)
            if nm:
                out.setdefault(nm, []).append((a, ti, u32(a)))
        a += 4
    return out

def vtable_slots(vt):
    """walk from vt+8 until a non-code word; returns [(addr, target)]"""
    slots = []
    a = vt + 8
    while True:
        t = u32(a)
        if t is None: break
        if not (0x02000000 <= t < 0x02000000 + N): break
        slots.append((a, t)); a += 4
        if len(slots) > 200: break
    return slots

if __name__ == "__main__":
    ti = enumerate_typeinfo()
    vg = vtable_groups()
    print("typeinfo objects: %d, vtable groups: %d" % (len(ti), len(vg)))
    pat = sys.argv[1] if len(sys.argv) > 1 else None
    for a, w0, nm in ti:
        if pat and not re.search(pat, nm): continue
        kind = "class" if w0 == VTBL_CLASS else ("si" if w0 == VTBL_SI else "vmi")
        bases = ""
        if w0 == VTBL_SI:
            b = u32(a+8) or 0
            bases = " : " + str(name_of_typeinfo(b) or ("0x%08X" % b))
        elif w0 == VTBL_VMI:
            cnt = u32(a+0xC) or 0
            bl = []
            for k in range(min(cnt, 8)):
                bt = u32(a+0x10+8*k); bf = u32(a+0x14+8*k) or 0
                off = bf >> 8
                bl.append("%s@%d" % (str(name_of_typeinfo(bt) or ("0x%08X"%bt)), off))
            bases = " : " + ", ".join(bl)
        vts = vg.get(nm, [])
        vts = [v for v in vts if v[0] > 0x020D2E00]
        print("0x%08X %-4s %-28s%s" % (a, kind, nm, bases))
        for (vt, t, ot) in vts:
            slots = vtable_slots(vt)
            print("      vtable 0x%08X offtop=%d slots=%d: %s" % (
                vt, ot if ot < 0x80000000 else ot-0x100000000, len(slots),
                " ".join("0x%08X" % t for _, t in slots)))
