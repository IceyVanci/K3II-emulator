
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

def go(period, n=20000000):
    cpu = Cpu(img, mode="strict", with_devices=True)
    cpu.irq_period = period
    cpu.irq_number = 5
    st = cpu.run(max_ins=n)
    return st

a = go(0)
print("no-irq  : ins=%d stop=%s wfi=%d console=%d" % (a["instructions"], a["stop_reason"], a["wfi"], a["console_chars"]))
print("          console:", repr(a["console"][:100]))
b = go(200000, 12000000)
print("irq/200k: ins=%d stop=%s wfi=%d irq=%s console=%d" % (
    b["instructions"], b["stop_reason"], b["wfi"], b["irq"], b["console_chars"]))
print("          console:", repr(b["console"][:200]))
