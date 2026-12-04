
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

def go(irq, period=50000, start=3500000, n=8000000):
    cpu = Cpu(img, mode="discovery", with_devices=True)
    cpu.irq_period, cpu.irq_number, cpu.irq_start = period, irq, start
    st = cpu.run(max_ins=n)
    return st

for irq in (27, 29, 30, 223 & 0x3FF):
    st = go(irq)
    print("irq %-4d: ins=%-9d stop=%-20s wfi=%-3d taken=%-4d writes=%-5d console=%d exc=%s"
          % (irq, st["instructions"], st["stop_reason"], st["wfi"], st["irq"]["taken"],
             st["device_writes"], st["console_chars"], st["exceptions"]["counts"]))
    print("            console: %r" % st["console"][:100])
