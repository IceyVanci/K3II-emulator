
import sys, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)
W = {}
for o in range(0, N - 4, 4):
    W[BASE + o] = int.from_bytes(img[o:o+4], "little")

def is_prologue(w):
    return (w & 0xFFFF4000) == 0xE92D4000 or ((w & 0xFF000000) == 0xE9000000 and ((w >> 16) & 0xF) == 0xD)

def func_start(site, back=0x800):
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
        if (w & 0xFF000000) not in (0xEB000000, 0xEA000000): continue
        d = w & 0xFFFFFF
        if d & 0x800000: d -= 0x1000000
        if ((BASE + off + 8) + d*4) & 0xFFFFFFFF == target:
            out.append(BASE + off)
    return out

cpu = Cpu(img, mode="strict", with_devices=True)
ex = set()
def on_code(uc, a, s, u): ex.add(a)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
cpu.run(max_ins=4000000)
print("executed pcs:", len(ex))

# 从显示函数入口向上 BFS，最多 4 层，找「有没有碰到执行过的代码」
frontier = [0x0266A4D0]
seen = set(frontier)
for depth in range(1, 5):
    nxt = []
    hits = []
    for f in frontier:
        for c in callers(f):
            if c in seen: continue
            seen.add(c)
            nxt.append(c)
            if c in ex:
                hits.append((f, c))
    print("depth %d: %d callers, %d of them EXECUTED" % (depth, len(nxt), len(hits)))
    for f, c in hits[:6]:
        print("    executed caller 0x%08X  ->  calls 0x%08X" % (c, f))
    if hits:
        break
    frontier = nxt[:200]
