
import sys
sys.path.insert(0, ".")
from k3ii.devices.clkctrl import ClockBlock
d = ClockBlock()
d.write(0x600, 0x1869F); d.write(0x608, 7)
print("load=%d ctrl=%d period=%d" % (d.timer_load, d.timer_ctrl, d.timer_period()))
d.raise_irq(27); d.write(0x60C, 1)
print("pending after ack: 0x%X" % d.pending, "status word:", hex(d.word(0x10C)))
