
import sys, math, collections
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
# 按 64 KiB 算熵，找可能的第二段代码/固件
def entropy(b):
    if not b: return 0.0
    c = collections.Counter(b)
    n = len(b)
    return -sum((v/n) * math.log2(v/n) for v in c.values())
print("按 64 KiB 分块的熵（只列 > 6.5 的，可能是代码或压缩数据）：")
rows = []
for off in range(0, len(img), 0x10000):
    e = entropy(img[off:off+0x10000])
    rows.append((e, off))
for e, off in sorted(rows, reverse=True)[:15]:
    print("   0x%08X  H=%.3f" % (BASE+off, e))
print()
print("整体熵: %.3f" % entropy(img))
