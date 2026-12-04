
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
c.run(max_ins=1_200_000_000)
t = list(c.router.tail)
print("tail entries:", len(t))
vals = collections.Counter(v for a, v in t if a == 0xD0002020)
print("0xD0002020 in tail:", sum(vals.values()), "values:", vals.most_common(4))
# 看看 tail 里最热的地址和值
cnt = collections.Counter(a for a, v in t)
print("tail hottest addrs:", [(("%08X" % a), n) for a, n in cnt.most_common(8)])
vv = collections.defaultdict(collections.Counter)
for a, v in t:
    vv[a][v] += 1
for a, n in cnt.most_common(4):
    print("   0x%08X values %s" % (a, [("%08X" % k, v) for k, v in vv[a].most_common(3)]))
