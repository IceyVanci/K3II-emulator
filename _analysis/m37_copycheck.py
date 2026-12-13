
import pathlib, sys
ROOT = pathlib.Path(r"F:\gfx100s-emulator\pentax")
sys.path.insert(0, str(ROOT))
from k3ii.engine.cpu import Cpu
from k3ii.host import core2boot
img = (ROOT/"_analysis"/"p0_image.bin").read_bytes()
cpu = Cpu(img); cpu.timer_enable = False
for kw in (dict(svc_mode="firmware"), dict(fatal_exec=True)):
    c = Cpu(img); c.timer_enable = False
    r = core2boot.boot(c, max_ins=600_000, **kw)
    print(kw, "ok=%r copy_equal=%r fatal=%r sv='%s'" % (r["ok"], r["copy_equal"], bool(r["fatal"]),
          "yes" if r.get("svc_firmware") else "no"))
