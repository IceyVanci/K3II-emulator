
import sys, time, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
buckets = collections.defaultdict(set)
def on_code(uc, a, s, u):
    buckets[c.ins // 1_000_000_000].add(a)
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
t0 = time.time()
s = c.run(max_ins=5_000_000_000)
el = time.time() - t0
print("elapsed %.1fs ins=%d stop=%s ticks=%d taken=%d wfi=%d console=%d journal=%d" % (
    el, s["instructions"], s["stop_reason"], s["timer_ticks"], s["irq"]["taken"],
    s["wfi"], s["console_chars"], s["journal"]))
print("distinct PCs per 1e9 bucket:")
for k in sorted(buckets):
    print("   bucket %d (ins %.0fe9..%.0fe9): %d" % (k, k, k+1, len(buckets[k])))
def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a, 4), "little")
    except Exception: return None
A = 0x409F8008
print("INIT state=0x%02X  per-cpu cur=0x%08X ready=0x%08X" % (
    int.from_bytes(c.mu.mem_read(A+0x3B,1),"little"), rd(0x409F6820) or 0, rd(0x409F6824) or 0))
r = c.journal.records[-1]
print("last journal: ins=%d pc=0x%08X %s addr=0x%08X %s" % (r.ins, r.pc, r.kind, r.addr, r.region))
