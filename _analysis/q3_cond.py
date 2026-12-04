
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)

def branches_to(target):
    bl, b = [], []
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
            (bl if op == 0x0B000000 else b).append(a)
    return bl, b

for t in (0x026C2550, 0x0266A4D0, 0x0266A53C, 0x02703F98, 0x022EC460):
    bl, b = branches_to(t)
    print("0x%08X  bl(%d)=%s  b(%d)=%s" % (t, len(bl), [hex(x) for x in bl][:8],
                                           len(b), [hex(x) for x in b][:8]))
