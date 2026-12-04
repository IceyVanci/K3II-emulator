
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

for n in (5, 10, 27):
    c = Cpu(img, mode="strict", with_devices=True)
    c.timer_enable = True
    c.run(max_ins=20_000_000)
    c.max_ins = 10**15
    def rd(a, cc=c):
        try: return int.from_bytes(cc.mu.mem_read(a, 4), "little")
        except Exception: return None
    # 走一次中断，抓 obj
    got = {}
    def on_code(uc, a, s, u):
        if a == 0x02125724 and "obj" not in got:
            got["obj"] = uc.reg_read(UC_ARM_REG_R0)
    c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
    c.mu.reg_write(UC_ARM_REG_CPSR, c.mu.reg_read(UC_ARM_REG_CPSR) & ~0x80)
    c.raise_irq(n)
    try:
        c.mu.emu_start(c.mu.reg_read(UC_ARM_REG_PC), 0, 0, 2000)
    except Exception:
        pass
    obj = got.get("obj")
    if obj:
        desc = rd(obj + 0xC)
        fn = rd(desc + 8) if desc else None
        print("irq %2d  obj=0x%08X  [obj+0xC]=0x%08X  [[obj+0xC]+8]=0x%08X" % (n, obj, desc or 0, fn or 0))
    else:
        print("irq %2d  obj not captured" % n)
