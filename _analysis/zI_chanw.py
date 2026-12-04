
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_WRITE, UC_HOOK_MEM_WRITE
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
W = [0x20A80000,0x20A88000,0x20A90000,0x20A94000,0x20AA0000,0x20AA8000,0x20AB0000,0x20AB4000]
cnt = collections.Counter()
first = {}
def on_w(uc, access, address, size, value, user):
    for w in W:
        if w <= address < w + 0x8000:
            cnt[w] += 1
            if w not in first:
                first[w] = (c.ins, address)
            break
c.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
s = c.run(max_ins=1_300_000_000)
print("ins=%d stop=%s" % (s["instructions"], s["stop_reason"]))
print("writes into the 8 channel windows:")
for w in W:
    f = first.get(w)
    print("   0x%08X  %-8d %s" % (w, cnt[w], ("first ins=%d addr=0x%08X" % f) if f else ""))
