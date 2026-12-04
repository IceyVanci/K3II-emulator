import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine.cpu import Cpu
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
cpu = Cpu(data, mode="strict", with_devices=True)
for b, e, p in cpu.mu.mem_regions():
    print("  0x%08X - 0x%08X  size=0x%X  perm=%d" % (b, e, e-b+1, p))
