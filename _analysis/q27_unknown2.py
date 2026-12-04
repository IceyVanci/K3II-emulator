
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
cpu.mu.mem_write(0x20040024, (1).to_bytes(4, "little"))
st = cpu.run(max_ins=8000000)
print("stop=%s ins=%d journal=%d" % (st["stop_reason"], st["instructions"], st["journal"]))
r = cpu.journal.records[-1]
print("type:", type(r))
print("attrs:", [a for a in dir(r) if not a.startswith("_")])
for a in ("ins", "pc", "kind", "addr", "size", "value", "region", "reason"):
    if hasattr(r, a):
        v = getattr(r, a)
        print("   %-8s %s" % (a, ("0x%08X" % v) if isinstance(v, int) and a != "ins" and a != "size" else v))
