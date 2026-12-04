
import sys, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.mu.mem_write(0x20040024, (1).to_bytes(4, "little"))
ex = set()
def on_code(uc, a, s, u):
    if cpu.ins > 3_500_000: ex.add(a)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=8000000)
print("discovery+preset: stop=%s ins=%d filled=%d console=%d journal=%d" % (
    st["stop_reason"], st["instructions"], st["filled_pages"], st["console_chars"], st["journal"]))
print("console:", repr(st["console"][:300]))
regs = collections.Counter()
for r in cpu.journal.records:
    if r.region == "UNMAPPED":
        regs[r.addr & ~0xFFF] += 1
print("unmapped pages touched (top 10):", [(hex(k), v) for k, v in regs.most_common(10)])
print("distinct filled pages:", len(cpu.filled))
print("executed PCs after 3.5M:", len(ex))
r2 = collections.Counter((a >> 16) << 16 for a in ex)
print("new hot regions:", [(hex(k), v) for k, v in r2.most_common(6)])
