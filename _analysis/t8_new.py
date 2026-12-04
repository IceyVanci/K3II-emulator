
import sys, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
before = set(); after = set()
def on_code(uc, a, s, u):
    if c.ins <= 25_000_000: before.add(a)
    else: after.add(a)
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=40_000_000)
new = after - before
print("ins=%d console=%d  before=%d after=%d  NEW in 25..40M=%d" % (
    s["instructions"], s["console_chars"], len(before), len(after), len(new)))
regs = collections.Counter((a >> 16) << 16 for a in new)
print("new PCs by 64K region:")
for k, v in regs.most_common(8):
    print("   0x%08X..   %d" % (k, v))
print("sample new PCs:", [hex(x) for x in sorted(new)[:10]])
