
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
rec = collections.Counter()
def rd(uc, a):
    try: return int.from_bytes(uc.mem_read(a, 4), "little")
    except Exception: return None
def on_code(uc, address, size, user):
    if address == 0x0281E804:
        r4 = uc.reg_read(UC_ARM_REG_R4)
        bus = rd(uc, r4)                 # [r4] = 总线对象
        ctrl = rd(uc, bus + 0x18) if bus else None
        val = rd(uc, ctrl) if ctrl else None
        rec[(bus, ctrl, val)] += 1
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=20_000_000)
print("console", s["console_chars"])
print("(bus_obj, [bus+0x18]=ctrl_ptr, *ctrl_ptr) at wait loop:")
for k, n in rec.most_common(6):
    print("   bus=0x%08X ctrl=0x%08X val=%s  x%d" % (k[0] or 0, k[1] or 0,
          ("0x%08X" % k[2]) if k[2] is not None else "?", n))
