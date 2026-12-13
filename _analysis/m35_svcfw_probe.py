
import pathlib, sys
ROOT = pathlib.Path(r"F:\gfx100s-emulator\pentax")
sys.path.insert(0, str(ROOT))
from k3ii.engine.cpu import Cpu
from k3ii.host import core2boot
img = (ROOT/"_analysis"/"p0_image.bin").read_bytes()
cpu = Cpu(img); cpu.timer_enable = False
res = core2boot.boot(cpu, max_ins=600_000, mmu="strict", svc_mode="firmware")
print("ok=%r ins=%d reason=%r fatal=%r" % (res["ok"], res["ins"], res["reason"], res["fatal"]))
print("svc=%r" % (res["svc"],))
print("sv=%r" % (res.get("svc_firmware"),))
print("ms=%r" % ({hex(a): v for a, v in res["milestones"].items()},))
print("final_pc=0x%08X" % res["final_pc"])
