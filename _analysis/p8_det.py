import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
for i in range(3):
    cpu = Cpu(img, mode="discovery", with_devices=True)
    cpu.timer_enable = True
    cpu.timer_irq = 27
    st = cpu.run(max_ins=3000000)
    print("run%d ins=%-9d stop=%-18s console=%r" % (i, st["instructions"], st["stop_reason"], st["console"][:80]))
