
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)

def rd(a):
    try: return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
    except Exception: return -1

hits = []
def on_code(uc, address, size, user):
    if address in (0x02703C78, 0x02703C98, 0x02703D14, 0x02703BB0):
        r4 = uc.reg_read(UC_ARM_REG_R4)
        hits.append((cpu.ins, address, r4, rd(r4 + 0x14) if r4 > 0x1000 else -1,
                     rd(r4 + 0x24) if r4 > 0x1000 else -1))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=4000000)
print("stop", st["stop_reason"], "ins", st["instructions"], "hits", len(hits))
print("last 14 hits: ins, site, r4, [r4+0x14]=target, [r4+0x24]=mask")
for h in hits[-14:]:
    print("   ins=%-9d site=0x%08X r4=0x%08X tgt=0x%08X mask=0x%08X" % h)
from collections import Counter
print("distinct targets:", Counter(h[3] for h in hits).most_common(8))
print("distinct masks  :", Counter(h[4] for h in hits).most_common(8))
