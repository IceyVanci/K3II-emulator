
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(max_ins=20000000)
print("ins=%d pc=%s stop=%s" % (st["instructions"], st["pc"], st["stop_reason"]))
for r in cpu.journal.records[-2:]:
    print("  #%d %s 0x%08X size=%d pc=0x%08X %s" % (r.seq, r.kind, r.addr, r.size, r.pc, r.reason))
print("writes=%d console=%d" % (st["device_writes"], st["console_chars"]))
