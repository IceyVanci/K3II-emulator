
import sys
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)

def bl_sites(target):
    out = []
    for off in range(0, N - 4, 4):
        w = int.from_bytes(img[off:off+4], "little")
        if (w & 0xFF000000) != 0xEB000000:
            continue
        d = w & 0xFFFFFF
        if d & 0x800000:
            d -= 0x1000000
        if ((BASE + off + 8) + d*4) & 0xFFFFFFFF == target:
            out.append(BASE + off)
    return out

DISP = 0x026C2550
sites = bl_sites(DISP)
print("callers of display init 0x%08X:" % DISP, [hex(s) for s in sites])

executed = set()
def on_code(uc, address, size, user):
    executed.add(address)
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=4000000)
print("stop", st["stop_reason"], "ins", st["instructions"], "distinct pc", len(executed))
print("display init executed?", DISP in executed)
for s in sites:
    print("   caller 0x%08X executed=%s" % (s, s in executed))

# 再问一句：这些 caller 各自又被谁调用
for s in sites:
    up = bl_sites(s)
    print("   callers of 0x%08X : %s" % (s, [hex(u) for u in up][:8]))
