
import struct, json, collections
LO = 0x40B1C000
buf = open("_analysis/sa_gpio_tab.bin","rb").read()
def W(a):
    o = a - LO
    if o < 0 or o+4 > len(buf): return None
    return struct.unpack_from("<I", buf, o)[0]
def single_bit(m): return m and (m & (m-1)) == 0 and m <= 0x80
rows = []
for a in range(LO, LO+len(buf), 4):
    v = W(a)
    if v is None or not (0xD0002000 <= v < 0xD0003000): continue
    obj = a - 0x14
    m = W(obj+0x24)
    if single_bit(m): rows.append((obj, v, m))
rows.sort()

# 1) image-pointing fields
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
END = BASE + len(img)
cnt = collections.Counter()
for obj, _, _ in rows:
    for i in range(18):
        w = W(obj+4*i)
        if w and BASE <= w < END: cnt[i*4] += 1
print("fields pointing into image:", dict(cnt))

# 2) semaphore density
sems = sorted({W(o+0x28) for o,_,_ in rows if W(o+0x28)})
print("distinct nonzero sem:", len(sems), "first=%08X last=%08X" % (sems[0], sems[-1]))
print("dense 0x40479534+8k ?", all(s == 0x40479534 + 8*k for k, s in enumerate(sems)))
print("null-sem registers:", ["0x%08X" % r for r,m in sorted({(v,m) for _,v,m in rows}) if W([o for o,vv,_ in rows if vv==r][0]+0x28) == 0])

# 3) bit accounting: 28 regs * 8 - missing = 165
byreg = collections.defaultdict(set)
for _, v, m in rows: byreg[v].add(m.bit_length()-1)
tot = sum(8 for _ in byreg)
miss = sum(8 - len(s) for s in byreg.values())
print("regs=%d  slots=%d  present=%d  missing=%d" % (len(byreg), tot, tot-miss, miss))
