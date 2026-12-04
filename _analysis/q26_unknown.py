
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
cpu.mu.mem_write(0x20040024, (1).to_bytes(4, "little"))
st = cpu.run(max_ins=8000000)
print("stop=%s ins=%d" % (st["stop_reason"], st["instructions"]))
recs = cpu.journal.records
for r in recs[-4:]:
    d = r.as_dict() if hasattr(r, "as_dict") else dict(r)
    print("  ", {k: (("0x%08X" % v) if isinstance(v, int) and v > 0xFFFF else v) for k, v in d.items()})
