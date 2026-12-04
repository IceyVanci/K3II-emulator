
import sys, hashlib
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

def run(n):
    c = Cpu(img, mode="strict", with_devices=True)
    c.timer_enable = True
    s = c.run(max_ins=n)
    body = "\n".join("%d|%X|%s|%X|%d|%s|%s" % (r.ins, r.pc, r.kind, r.addr, r.size, r.region, r.reason)
                     for r in c.journal.records)
    return s, hashlib.sha256(body.encode()).hexdigest()[:12]

a, ha = run(20_000_000)
b, hb = run(20_000_000)
print("run1 ins=%d stop=%s console=%d journal=%d wfi=%d sig=%s" % (
    a["instructions"], a["stop_reason"], a["console_chars"], a["journal"], a["wfi"], ha))
print("run2 ins=%d stop=%s console=%d journal=%d wfi=%d sig=%s" % (
    b["instructions"], b["stop_reason"], b["console_chars"], b["journal"], b["wfi"], hb))
print("IDENTICAL:", ha == hb and a["console_chars"] == b["console_chars"] and a["wfi"] == b["wfi"])
