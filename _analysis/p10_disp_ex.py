
import sys
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
ex = set()
def on_code(uc, a, s, u):
    ex.add(a)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=4000000)
print("ins", st["instructions"], "distinct pc", len(ex))
checks = {
    "display_init": 0x026C2550,
    "mid 0x0266A53C": 0x0266A53C,
    "func_start 0x0266A4D0": 0x0266A4D0,
    "caller1 0x0266B6E4": 0x0266B6E4,
    "caller2 0x026705DC": 0x026705DC,
    "caller3 0x02672F80": 0x02672F80,
    "tail 0x026C2C94": 0x026C2C94,
}
for k, v in checks.items():
    print("   %-24s 0x%08X executed=%s" % (k, v, v in ex))
# 该函数体内执行到的最大/最小地址（若执行过）
body = [a for a in ex if 0x0266A4D0 <= a < 0x0266A640]
print("   executed PCs inside 0x0266A4D0..0x0266A640:", len(body),
      ("range %08X..%08X" % (min(body), max(body))) if body else "")
