
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
r8 = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")
print("恢复后 vfp_skips=%d" % cpu.vfp_skips)
cpu._stop_reason = ""
r = cpu.run(entry=uc.reg_read(15), max_ins=cpu.ins + 200_000)
print("跑 20 万条: stop=%s vfp_skips=%d" % (r.get("stop_reason"), cpu.vfp_skips))
