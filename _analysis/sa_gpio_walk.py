
import struct
LO = 0x40B1C000
buf = open("_analysis/sa_gpio_tab.bin","rb").read()
HI = LO + len(buf)
def W(a):
    o = a - LO
    if o < 0 or o+4 > len(buf): return None
    return struct.unpack_from("<I", buf, o)[0]

def single_bit(m): return m and (m & (m-1)) == 0 and m <= 0x80
rows = []
for a in range(LO, HI, 4):
    v = W(a)
    if v is None or not (0xD0002000 <= v < 0xD0003000): continue
    obj = a - 0x14
    m = W(obj+0x24)
    if single_bit(m): rows.append(obj)
rows.sort()

# walk from first descriptor using +0x40 (next = &nextnode->next)
start = rows[0]
cur = start
seen = []
for _ in range(600):
    nxt = W(cur + 0x40)
    if nxt is None: seen.append((cur, "OUT-OF-DUMP")); break
    node = nxt - 0x40
    seen.append((cur, node))
    if node == start: break
    if node < LO or node + 0x48 > HI:
        seen.append((node, "OUT-OF-RANGE")); break
    cur = node

print("list walk from 0x%08X : %d hops" % (start, len(seen)))
for a, b in seen[:5]:
    print("   0x%08X -> 0x%08X" % (a, b))
print("   ...")
for a, b in seen[-4:]:
    print("   0x%08X -> 0x%08X" % (a, b))

nodes = [a for a, b in seen]
in_tab = [n for n in nodes if n in set(rows)]
print()
print("nodes visited=%d, of which in the 165-pin table=%d" % (len(nodes), len(in_tab)))

print()
print("=== nodes NOT in the 165 set (dump their 18 dwords if in dump) ===")
for n in nodes:
    if n in set(rows): continue
    if not (LO <= n and n + 0x48 <= HI):
        print("  0x%08X  (outside dump)" % n); continue
    ws = [W(n+i*4) for i in range(18)]
    print("  0x%08X : %s" % (n, " ".join("%08X" % (w if w is not None else 0) for w in ws)))
    for i, w in enumerate(ws):
        if w and 0xD0000000 <= w < 0xD0003000:
            print("        +0x%02X = 0x%08X  <-- MMIO" % (i*4, w))
