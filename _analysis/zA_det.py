
import sys, hashlib
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
def run(n):
    c = Cpu(img, mode="strict", with_devices=True)
    c.timer_enable = True
    s = c.run(max_ins=n)
    key = ("%d|%d|%d|%d" % (s["instructions"], s["timer_ticks"], s["wfi"], s["journal"])).encode()
    return s, hashlib.sha256(key).hexdigest()[:12]
a, ha = run(1_200_000_000)
b, hb = run(1_200_000_000)
print("run1 ins=%d ticks=%d wfi=%d console=%d journal=%d sig=%s" % (
    a["instructions"], a["timer_ticks"], a["wfi"], a["console_chars"], a["journal"], ha))
print("run2 ins=%d ticks=%d wfi=%d console=%d journal=%d sig=%s" % (
    b["instructions"], b["timer_ticks"], b["wfi"], b["console_chars"], b["journal"], hb))
print("IDENTICAL:", ha == hb and a["instructions"] == b["instructions"])
