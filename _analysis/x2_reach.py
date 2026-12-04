
import sys
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
for timer in (False, True):
    c = Cpu(img, mode="strict", with_devices=True)
    c.timer_enable = timer
    ex = set()
    def on_code(uc, a, s, u): ex.add(a)
    c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
    st = c.run(max_ins=30_000_000)
    # 函数区间内有几个 PC 被执行
    f = [a for a in ex if 0x022ED46C <= a < 0x022ED74C]
    print("timer=%s ins=%d console=%d  PCs in 0x022ED46C..0x022ED74C = %d" % (
        timer, st["instructions"], st["console_chars"], len(f)))
    print("   sample:", [hex(x) for x in sorted(f)[:8]])
    for name, a in (("0x022ED46C", 0x022ED46C), ("0x022ED474", 0x022ED474),
                    ("0x022ED720", 0x022ED720), ("0x022ED748", 0x022ED748)):
        print("   %s executed=%s" % (name, a in ex))
