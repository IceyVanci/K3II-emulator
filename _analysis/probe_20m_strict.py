
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(max_ins=20000000)
print("ins=%d stop=%s pc=%s writes=%d console=%d" % (
    st["instructions"], st["stop_reason"], st["pc"], st["device_writes"], st["console_chars"]))
print("journal:", st["journal"], "unmapped:", len([r for r in cpu.journal.records if r.region=="UNMAPPED"]))
print("wfi:", st["wfi"])
