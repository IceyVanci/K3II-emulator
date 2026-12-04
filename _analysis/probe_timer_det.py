
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

def go():
    c = Cpu(img, mode="discovery", with_devices=True)
    c.timer_enable = True
    c.timer_irq = 27
    st = c.run(max_ins=4000000)
    return (st["instructions"], st["timer_ticks"], st["irq"]["taken"],
            st["console"], st["device_writes"], st["exceptions"]["counts"].get("irq"))

a = go(); b = go()
print("A:", a)
print("B:", b)
print("IDENTICAL:", a == b)
