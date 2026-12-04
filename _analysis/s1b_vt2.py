# -*- coding: utf-8 -*-
"""s1b_vt2: image-wide RTTI census (all typeinfo objects, their names and vtable slots)."""
import struct, re, collections, sys
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read(); N = len(data)
ABI = (0x020D5114, 0x020D5124, 0x020D5134)
def u32(a):
    if a < BASE or a + 4 > BASE + N:
        return None
    return struct.unpack_from("<I", data, a - BASE)[0]
def name_at(p):
    if not (BASE <= p < BASE + N):
        return None
    o = p - BASE
    s = data[o:o+64]
    end = s.find(b"\x00")
    if end > 0:
        s = s[:end]
    try:
        t = s.decode("ascii")
    except Exception:
        return None
    m = re.fullmatch(r"(\d{1,2})([A-Za-z_][A-Za-z0-9_]*)", t)
    if m and int(m.group(1)) == len(m.group(2)):
        return m.group(2)
    if 2 <= len(t) <= 63 and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", t):
        return t
    return None
# 1) find typeinfo objects image-wide
ti = []
for k in range(N // 4):
    a = BASE + k * 4
    if u32(a) in ABI:
        nm = name_at(u32(a + 4) or 0)
        if nm:
            ti.append((a, nm))
print("typeinfo objects image-wide:", len(ti))
print("  in 0x020D0xxx..0x020D5xxx:", sum(1 for a, n in ti if 0x020D0000 <= a < 0x020D6000))
rest = [t for t in ti if not (0x020D0000 <= t[0] < 0x020D6000)]
print("  elsewhere:", len(rest))
for a, n in rest[:60]:
    print("    typeinfo 0x%08X 0x%08X %s" % (a, u32(a), n))
# 2) index typeinfo and find refs
tset = {}
for a, n in ti:
    tset[a] = n
slots = collections.defaultdict(list)
for k in range(N // 4):
    w = u32(BASE + k * 4)
    if w in tset:
        slots[w].append(BASE + k * 4)
hi = 0x02A00000
print("--- typeinfo whose refs land in 0x02A00000..0x02B00000 (GUI/presentation vtable area) ---")
for a, n in ti:
    r = [x for x in slots.get(a, []) if hi <= x < 0x02B00000]
    if r:
        print("    %-30s typeinfo 0x%08X  refs %s" % (n, a, ["0x%08X" % x for x in r]))