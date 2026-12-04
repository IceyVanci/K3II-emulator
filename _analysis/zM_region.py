
import sys, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
ex = set()
def on_code(uc, a, s, u):
    if 0x026C0000 <= a < 0x026E0000:
        ex.add(a)
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
c.run(max_ins=1_300_000_000)
print("PCs executed in 0x026C0000..0x026E0000:", len(ex))
b = collections.Counter((a >> 12) << 12 for a in ex)
print("by 4K page (top 12):")
for k, v in b.most_common(12):
    print("   0x%08X  %d" % (k, v))
print("min=0x%08X max=0x%08X" % (min(ex), max(ex)) if ex else "none")
