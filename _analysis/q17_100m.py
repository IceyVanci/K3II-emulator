
import sys
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 29
ex = set()
def on_code(uc, a, s, u): ex.add(a)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=100000000)
def rd(a):
    try: return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
    except Exception: return None
print("irq29 100M: stop=%s ins=%d ticks=%d taken=%d wfi=%d console=%d" % (
    st["stop_reason"], st["instructions"], st["timer_ticks"], st["irq"]["taken"],
    st["wfi"], st["console_chars"]))
print("console:", repr(st["console"][:400]))
print("exc:", st["exceptions"]["counts"], "journal", st["journal"])
print("kernel time:", rd(0x403081E0))
print("distinct pc:", len(ex))
for name, a in (("display_init 0x026C2550", 0x026C2550),
                ("disp caller 0x0266A4D0", 0x0266A4D0),
                ("INIT entry 0x022E7B38", 0x022E7B38),
                ("EMTsk entry 0x02614458", 0x02614458)):
    print("   %-26s executed=%s" % (name, a in ex))
rng = [a for a in ex if 0x026C0000 <= a < 0x026E0000]
print("executed PCs in 0x026C0000..0x026E0000:", len(rng))
