
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

def go(period, number=5, n=800000):
    cpu = Cpu(img, mode="strict", with_devices=True)
    cpu.irq_period, cpu.irq_number = period, number
    st = cpu.run(max_ins=n)
    return st, cpu

a, ca = go(0)
b, cb = go(5000, 5)
for tag, st in (("no-irq", a), ("irq5/5000", b)):
    print("%-10s ins=%d stop=%s journal=%d writes=%d console=%d exc=%s irq=%s"
          % (tag, st["instructions"], st["stop_reason"], st["journal"],
             st["device_writes"], st["console_chars"], st["exceptions"]["counts"], st["irq"]))
print("same console:", a["console"] == b["console"])
