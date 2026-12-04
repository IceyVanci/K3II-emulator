
import sys
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)
# 函数起点：往上找 push {...,lr}
def func_start(site, back=0x300):
    a = site & ~3
    for k in range(4, back, 4):
        c = a - k
        o = c - BASE
        if o < 0: break
        w = int.from_bytes(img[o:o+4], "little")
        if (w & 0x0F2D4000) == 0x092D4000:
            return c
    return None
start = func_start(0x021255A0)
print("range-register fn start:", hex(start) if start else None)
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
    print("callers: %d %s" % (len(cs), [hex(x) for x in cs[:12]]))
    c = Cpu(img, mode="strict", with_devices=True)
    c.timer_enable = True
    ex = set()
    def on_code(uc, a, s, u): ex.add(a)
    c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
    c.run(max_ins=1_140_000_000)
    print("caller executed?", [(hex(x), x in ex) for x in cs[:12]])
