
import sys, copy
sys.path.insert(0, ".")
from k3ii.board import load
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

def go(force_val):
    b = copy.deepcopy(load("k3ii"))
    if force_val is not None:
        d = [x for x in b["devices"] if x["name"] == "dsp-exc"][0]
        d["force"] = {hex(o): hex(force_val) for o in (0x18, 0x1C, 0x28, 0x2C, 0x38, 0x3C, 0x48, 0x4C)}
    cpu = Cpu(img, mode="discovery", with_devices=True, board=b)
    cpu.timer_enable = True
    cpu.timer_irq = 27
    return cpu.run(max_ins=3000000)

for tag, v in (("默认(0)", None), ("全 0xFFFFFFFF", 0xFFFFFFFF)):
    st = go(v)
    print("%-14s ins=%-9d stop=%-20s console=%d" % (tag, st["instructions"], st["stop_reason"], st["console_chars"]))
    print("               %r" % st["console"][:110])
