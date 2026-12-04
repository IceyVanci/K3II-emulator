
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
rec = []
def rd(uc, a):
    try: return int.from_bytes(uc.mem_read(a, 4), "little")
    except Exception: return None
def on_code(uc, address, size, user):
    if address == 0x02125724:
        obj = uc.reg_read(UC_ARM_REG_R0)
        p8 = rd(uc, obj + 8) if obj else None
        b1 = None
        if p8:
            try: b1 = uc.mem_read(p8 + 1, 1)[0]
            except Exception: b1 = None
        pC = rd(uc, obj + 0xC) if obj else None
        fn = rd(uc, pC + 8) if pC else None
        rec.append((cpu.ins, obj, p8, b1, pC, fn))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=20000000)
print("irq taken", st["irq"]["taken"], "records", len(rec))
print("(ins, obj, [obj+8], byte[[obj+8]+1], [obj+0xC], [[obj+0xC]+8])")
for x in rec[:6]:
    print("   ins=%-9d obj=0x%08X p8=0x%08X b1=%-4s pC=0x%08X fn=0x%08X" % (
        x[0], x[1] or 0, x[2] or 0, str(x[3]), x[4] or 0, x[5] or 0))
print("distinct obj:", collections.Counter(x[1] for x in rec).most_common(4))
print("distinct b1 :", collections.Counter(x[3] for x in rec).most_common(4))
