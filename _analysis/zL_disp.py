
import sys
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
ex = set()
def on_code(uc, a, s, u): ex.add(a)
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=1_300_000_000)
print("ins=%d console=%d distinct_pc=%d" % (s["instructions"], s["console_chars"], len(ex)))
checks = {
    "display_init 0x026C2550": 0x026C2550,
    "disp_fn 0x0266A4D0": 0x0266A4D0,
    "disp_mid 0x0266A53C": 0x0266A53C,
    "disp_tail 0x026C2C94": 0x026C2C94,
    "INIT entry 0x022E7B38": 0x022E7B38,
    "EMTsk 0x02614458": 0x02614458,
    "master init 0x022ED46C": 0x022ED46C,
    "file open 0x026F0AD4": 0x026F0AD4,
    "block step 0x025D5CBC": 0x025D5CBC,
}
for name, a in checks.items():
    print("   %-26s executed=%s" % (name, a in ex))
rng = [a for a in ex if 0x026C0000 <= a < 0x026E0000]
print("executed PCs in display region 0x026C0000..0x026E0000:", len(rng))
