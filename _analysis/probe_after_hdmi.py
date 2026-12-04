
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(max_ins=12000000)
print("ins=%d stop=%s pc=%s writes=%d console=%d" % (
    st["instructions"], st["stop_reason"], st["pc"], st["device_writes"], st["console_chars"]))
print("console:", repr(st["console"][:200]))
for r in cpu.journal.records[-3:]:
    print("   #%d %s 0x%08X size=%d pc=0x%08X %s" % (r.seq, r.kind, r.addr, r.size, r.pc, r.reason))
print("wfi:", st["wfi"], "timer_ticks:", st["timer_ticks"])
