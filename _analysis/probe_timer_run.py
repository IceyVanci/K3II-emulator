
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
for irq in (27, 29, 30):
    cpu = Cpu(img, mode="discovery", with_devices=True)
    cpu.timer_irq = irq
    st = cpu.run(max_ins=8000000)
    print("timer_irq=%-3d ins=%-9d stop=%-20s ticks=%-4d taken=%-4d writes=%-5d console=%d exc=%s"
          % (irq, st["instructions"], st["stop_reason"], st["timer_ticks"], st["irq"]["taken"],
             st["device_writes"], st["console_chars"], st["exceptions"]["counts"]))
