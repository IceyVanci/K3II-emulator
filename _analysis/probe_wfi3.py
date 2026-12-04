
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

def go(period, start, n):
    cpu = Cpu(img, mode="strict", with_devices=True)
    cpu.irq_period, cpu.irq_number, cpu.irq_start = period, 5, start
    return cpu.run(max_ins=n)

a = go(0, 0, 20000000)
print("no-irq : ins=%d stop=%s wfi=%d console=%d" % (a["instructions"], a["stop_reason"], a["wfi"], a["console_chars"]))
print("         console:", repr(a["console"][:120]))
for start in (1000000, 2000000, 3000000):
    b = go(100000, start, 20000000)
    print("irq@%d: ins=%d stop=%s wfi=%d taken=%d console=%d" % (
        start, b["instructions"], b["stop_reason"], b["wfi"], b["irq"]["taken"], b["console_chars"]))
