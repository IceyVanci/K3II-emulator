
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)
W = {}
for o in range(0, N - 4, 4):
    W[BASE + o] = int.from_bytes(img[o:o+4], "little")

def is_prologue(w):
    return (w & 0x0F2D4000) == 0x092D4000 or ((w & 0x0E000000) == 0x08000000 and ((w >> 16) & 0xF) == 0xD)

def func_start(site, back=0x400):
    a = site & ~3
    for k in range(4, back, 4):
        c = a - k
        if c < BASE: return None
        w = W.get(c)
        if w is not None and is_prologue(w):
            return c
    return None

def callers(target):
    out = []
    for off in range(0, N - 4, 4):
        w = int.from_bytes(img[off:off+4], "little")
        op = w & 0x0F000000
        if op not in (0x0B000000, 0x0A000000):
            continue
        d = w & 0xFFFFFF
        if d & 0x800000:
            d -= 0x1000000
        a = BASE + off
        if ((a + 8) + d*4) & 0xFFFFFFFF == target:
            out.append(a)
    return out

for site in (0x0213EE60, 0x0213EE74, 0x0213EEAC):
    st = func_start(site)
    print("site 0x%08X -> start 0x%08X" % (site, st if st else 0))
    if st:
        cs = callers(st)
        print("   callers:", [hex(c) for c in cs][:12], "count", len(cs))

# 也看看 0x021537E0 是什么（被写进 TCB+0x40 的常量）
print()
print("0x021537E0 处的内容:", img[0x021537E0-BASE:0x021537E0-BASE+32].hex())
