
import sys, hashlib, json, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()

def run(timer, n, collect=False):
    c = Cpu(img, mode="strict", with_devices=True)
    if timer:
        c.timer_enable = True
    ex = set()
    if collect:
        def on_code(uc, a, s, u): ex.add(a)
        c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
    s = c.run(max_ins=n)
    body = "\n".join(json.dumps(r.__dict__ if hasattr(r,'__dict__') else [r.ins, r.pc, r.kind, r.addr, r.size, r.region, r.reason], sort_keys=True, default=str) for r in c.journal.records)
    h = hashlib.sha256(body.encode()).hexdigest()[:12]
    return s, h, ex

for label, timer, n, coll in (("timer 8M #1", True, 8_000_000, False),
                              ("timer 8M #2", True, 8_000_000, False),
                              ("timer 20M", True, 20_000_000, True)):
    s, h, ex = run(timer, n, coll)
    print("%-12s ins=%-9d stop=%-18s ticks=%-4d taken=%-4d console=%d journal=%-5d sig=%s%s" % (
        label, s["instructions"], s["stop_reason"], s["timer_ticks"], s["irq"]["taken"],
        s["console_chars"], s["journal"], h, ("  pc_distinct=%d" % len(ex)) if coll else ""))
    if coll:
        print("   console:", repr(s["console"][:200]))
        regs = collections.Counter((a >> 16) << 16 for a in ex)
        print("   hot regions:", [(hex(k), v) for k, v in regs.most_common(6)])
        for name, a in (("display 0x026C2550", 0x026C2550), ("dispfn 0x0266A4D0", 0x0266A4D0)):
            print("   %s executed=%s" % (name, a in ex))
