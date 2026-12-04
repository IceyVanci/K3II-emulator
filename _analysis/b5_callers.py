
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
# 找函数起点（往上找 push {...,lr}）
def func_start(site, back=0x200):
    a = site & ~3
    for k in range(4, back, 4):
        c = a - k
        o = c - BASE
        if o < 0: break
        w = int.from_bytes(img[o:o+4], "little")
        if (w & 0x0F2D4000) == 0x092D4000:
            return c
    return None
start = func_start(0x02123204)
print("install fn start candidate:", hex(start) if start else None)

def callers(target):
    out = []
    for off in range(0, N - 4, 4):
        w = int.from_bytes(img[off:off+4], "little")
        op = w & 0x0F000000
        if op != 0x0B000000: continue
        d = w & 0xFFFFFF
        if d & 0x800000: d -= 0x1000000
        a = BASE + off
        if ((a + 8) + d*4) & 0xFFFFFFFF == target:
            out.append(a)
    return out

if start:
    cs = callers(start)
    print("callers of 0x%08X: %d" % (start, len(cs)))
    for a in cs[:20]:
        print("   ", hex(a))
