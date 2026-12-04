
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
from k3ii.engine.secondcore import SecondCore
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
host, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
core = SecondCore(host)
print("prepare:", core.prepare_keys())
print("初始 0xD0002054=0x%08X 0xD000200C=0x%08X" % (core.u32(0xD0002054), core.u32(0xD000200C)))
core.set_key("af", True); core.set_key("s2", False); core.set_key("s1", False)
print("设置后 0xD0002054=0x%08X 0xD000200C=0x%08X" % (core.u32(0xD0002054), core.u32(0xD000200C)))
print("读回:", core.read_keys())
core.set_key("af", False); core.set_key("s2", True); core.set_key("s1", True)
print("反向 0xD0002054=0x%08X 0xD000200C=0x%08X" % (core.u32(0xD0002054), core.u32(0xD000200C)))
print("读回:", core.read_keys())
