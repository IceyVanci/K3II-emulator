
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)
hits = []
for off in range(0, N - 4, 4):
    w = int.from_bytes(img[off:off+4], "little")
    # strb rT,[rN,#0x3F]  (无条件)
    if (w & 0xFFFFF000) == 0xE5C0003F:
        hits.append((BASE + off, (w >> 12) & 0xF, (w >> 16) & 0xF))
print("strb rT,[rN,#0x3F] sites: %d" % len(hits))
for a, rt, rn in hits[:20]:
    print("   0x%08X  strb r%d,[r%d,#0x3F]" % (a, rt, rn))
