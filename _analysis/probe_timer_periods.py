
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
dev = None
def go(period_override):
    c = Cpu(img, mode="discovery", with_devices=True)
    c.timer_enable = True
    c.timer_irq = 27
    # 覆盖定时器周期：直接改设备里的 load 值（写 0x600）
    if period_override is not None:
        for d in c.router.devices:
            if hasattr(d, "timer_load"):
                d.write(0x600, period_override - 1)
    st = c.run(max_ins=6000000)
    return st
for p in (100000, 10000, 1000, 1000000):
    st = go(p)
    print("period=%-8d ins=%-9d stop=%-18s ticks=%-5d taken=%-4d writes=%-5d console=%d" % (
        p, st["instructions"], st["stop_reason"], st["timer_ticks"], st["irq"]["taken"],
        st["device_writes"], st["console_chars"]))
