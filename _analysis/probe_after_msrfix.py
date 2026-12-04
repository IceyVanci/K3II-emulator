
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
st = cpu.run(max_ins=4000000)
print("timer ON : ins=%d stop=%s ticks=%d taken=%d writes=%d console=%d" % (
    st["instructions"], st["stop_reason"], st["timer_ticks"], st["irq"]["taken"],
    st["device_writes"], st["console_chars"]))
print("console:", repr(st["console"][:200]))
print("exc:", st["exceptions"]["counts"])
