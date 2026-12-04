
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
for d in cpu.router.devices:
    if d.name == "usio" or type(d).__name__ == "Usio":
        print("设备", d.name, type(d).__name__, "attrs:", sorted(k for k in d.__dict__))
# 直接构造一个看看
from k3ii.devices.usio import Usio
u = Usio()
print("新构造 Usio attrs:", sorted(k for k in u.__dict__))
