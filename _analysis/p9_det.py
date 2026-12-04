
import sys, hashlib, json
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin", "rb").read()

def run_once(timer, n):
    c = Cpu(img, mode="strict", with_devices=True)
    if timer:
        c.timer_enable = True
        c.timer_irq = 27
    s = c.run(max_ins=n)
    j = c.journal.records
    body = "\n".join(json.dumps(r, sort_keys=True, default=str) for r in j)
    h = hashlib.sha256(body.encode()).hexdigest()[:16]
    return (s["instructions"], s["stop_reason"], s["timer_ticks"],
            s["irq"]["taken"], s["console_chars"], len(j), h)

for label, timer, n in (("baseline 4M", False, 4_000_000), ("timer 20M", True, 20_000_000)):
    a = run_once(timer, n)
    b = run_once(timer, n)
    print(label)
    print("   run1:", a)
    print("   run2:", b)
    print("   IDENTICAL:", a == b)
