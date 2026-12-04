
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
rec = collections.Counter()
samples = []
def on_code(uc, address, size, user):
    if address == 0x0281E804:
        r4 = uc.reg_read(UC_ARM_REG_R4)
        try:
            p = int.from_bytes(uc.mem_read(r4 + 0x18, 4), "little")
            v = int.from_bytes(uc.mem_read(p, 4), "little")
        except Exception:
            p, v = -1, -1
        rec[(p, v)] += 1
        if len(samples) < 6:
            samples.append((c.ins, r4, p, v))
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=20_000_000)
print("console", s["console_chars"])
print("(ctrl_addr, ctrl_value) at the wait loop:", [(hex(k[0]), hex(k[1]), n) for k, n in rec.most_common(6)])
print("samples:", [(i, hex(r), hex(p), hex(v)) for i, r, p, v in samples])
