
import sys, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
ex = set()
def on_code(uc, a, s, u): ex.add(a)
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=1_300_000_000)
print("ins=%d stop=%s console=%d distinct_pc=%d" % (
    s["instructions"], s["stop_reason"], s["console_chars"], len(ex)))
regs = collections.Counter((a >> 16) << 16 for a in ex)
print("top regions:", [(hex(k), v) for k, v in regs.most_common(8)])
