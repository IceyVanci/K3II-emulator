
import sys
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
ex = set()
def on_code(uc, a, s, u): ex.add(a)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=20000000)
print("ins", st["instructions"], "ticks", st["timer_ticks"], "distinct pc", len(ex))
sites = [0x021398A4, 0x021398B4, 0x02139DF0, 0x02139E48,
         0x02128D90, 0x02128F20, 0x0212922C, 0x021293C4, 0x0212946C,
         0x0212948C, 0x0212974C, 0x02129A24, 0x02129A9C, 0x02129C8C,
         0x0213D560, 0x0213D568, 0x02125718, 0x02122AA8]
for a in sites:
    print("   0x%08X  executed=%s" % (a, a in ex))
# 统计 0x02128xxx-0x021299xx 区间的执行覆盖
rng = [a for a in ex if 0x02128000 <= a < 0x0212A000]
print("executed PCs in 0x02128000..0x0212A000:", len(rng))
rng2 = [a for a in ex if 0x0213D400 <= a < 0x0213D600]
print("executed PCs in 0x0213D400..0x0213D600:", len(rng2))
