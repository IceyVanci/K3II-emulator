
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
cpu.mu.mem_write(0x20040024, (1).to_bytes(4, "little"))
cpu.mu.mem_map(0x20D50000, 0x1000)
st = cpu.run(max_ins=8000000)
print("strict+preset+map: stop=%s ins=%d journal=%d console=%d ticks=%d taken=%d wfi=%d" % (
    st["stop_reason"], st["instructions"], st["journal"], st["console_chars"],
    st["timer_ticks"], st["irq"]["taken"], st["wfi"]))
print("console:", repr(st["console"][:200]))
if cpu.journal.records:
    r = cpu.journal.records[-1]
    print("last journal:", r.ins, "pc=0x%08X" % r.pc, r.kind, "addr=0x%08X" % r.addr,
          "size", r.size, r.region, r.reason)
unm = [x for x in cpu.journal.records if x.region == "UNMAPPED"]
print("unmapped records:", len(unm), [(hex(x.addr), x.reason) for x in unm[-4:]])
