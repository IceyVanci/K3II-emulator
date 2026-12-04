
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

def go():
    c = Cpu(img, mode="strict", with_devices=True)
    c.irq_period, c.irq_number, c.irq_start = 4000, 5, 655000
    st = c.run(max_ins=700000)
    return (st["instructions"], st["irq"]["raised"], st["irq"]["taken"],
            st["console"], st["device_writes"], st["exceptions"]["counts"].get("irq", 0))

a = go(); b = go()
print("run A:", a)
print("run B:", b)
print("IDENTICAL:", a == b)
