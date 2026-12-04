
import sys, struct, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def W(a): return struct.unpack_from("<I", img, a-BASE)[0]
for v in (0x022ED66C, 0x022ED660):
    pat = struct.pack("<I", v); j=-1; hits=[]
    while True:
        j = img.find(pat, j+1)
        if j<0: break
        hits.append(BASE+j)
    print("literal %08X count=%d sites=%s" % (v, len(hits), ["%08X"%h for h in hits[:8]]))

cpu = Cpu(open("_analysis/p0_image.bin","rb").read(), mode="discovery", with_devices=True)
cnt = collections.Counter()
def h(uc, addr, size, user):
    if 732300 <= cpu.ins <= 3539000:
        cnt[addr >> 12] += 1
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h)
st = cpu.run(max_ins=4000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
print("top code pages between 732k and 3.54M:")
for p, n in cnt.most_common(15):
    print("   0x%08X  %d" % (p << 12, n))
