
import sys, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
ex = set(); cnt = collections.Counter()
def on_code(uc, a, s, u):
    ex.add(a)
    if c.ins > 20_000_000: cnt[a] += 1
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=30_000_000)
print("ins=%d stop=%s console=%d distinct_pc=%d" % (s["instructions"], s["stop_reason"], s["console_chars"], len(ex)))
r = c.journal.records[-1]
print("last: pc=0x%08X %s addr=0x%08X %s %s" % (r.pc, r.kind, r.addr, r.region, r.reason))
print("hot PCs 20..30M:", [(hex(a), n) for a, n in cnt.most_common(5)])
for name, a in (("display 0x026C2550", 0x026C2550), ("dispfn 0x0266A4D0", 0x0266A4D0)):
    print("   %s executed=%s" % (name, a in ex))
print("pc now = 0x%08X" % c.mu.reg_read(15))
