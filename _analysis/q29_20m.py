
import sys, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.mu.mem_write(0x20040024, (1).to_bytes(4, "little"))
ex = set()
def on_code(uc, a, s, u): ex.add(a)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=20000000)
print("stop=%s ins=%d filled=%d console=%d journal=%d" % (
    st["stop_reason"], st["instructions"], st["filled_pages"], st["console_chars"], st["journal"]))
print("console:", repr(st["console"][:400]))
print("distinct pc:", len(ex))
for name, a in (("display_init 0x026C2550", 0x026C2550),
                ("display fn 0x0266A4D0", 0x0266A4D0),
                ("INIT 0x022E7B38", 0x022E7B38),
                ("EMTsk 0x02614458", 0x02614458)):
    print("   %-24s executed=%s" % (name, a in ex))
regs = collections.Counter((a >> 16) << 16 for a in ex)
print("hot regions:", [(hex(k), v) for k, v in regs.most_common(8)])
