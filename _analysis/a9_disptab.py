
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)
hits = []
for off in range(0, N - 4, 4):
    v = int.from_bytes(img[off:off+4], "little")
    if 0x02660000 <= v < 0x02680000:
        hits.append((BASE + off, v))
print("data words pointing into 0x02660000..0x02680000: %d" % len(hits))
for a, v in hits[:30]:
    print("   [0x%08X] = 0x%08X" % (a, v))
