
import sys, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)

def rd32(uc, a):
    try: return struct.unpack("<I", uc.mem_read(a,4))[0]
    except Exception as e: return "ERR:%s" % type(e).__name__

state = {"done": False}
def h(uc, addr, size, user):
    if state["done"]: return
    state["done"] = True
    r2 = uc.reg_read(A.UC_ARM_REG_R2); r3 = uc.reg_read(A.UC_ARM_REG_R3)
    print("at 0x02151F94: r2=%08X r3=%08X" % (r2, r3))
    eff = (r2 + ((r3 << 2) & 0xFFFFFFFF)) & 0xFFFFFFFF
    print("  eff addr (32-bit add) = %08X" % eff)
    for a in (0x02173A8C, 0x01553A8C, 0x02173958, 0x02173A88, 0x02173A90):
        print("  [%08X] = %s" % (a, rd32(uc, a)))
    try:
        m = uc.mem_read(eff, 4); print("  mem_read(eff) =", m.hex())
    except Exception as e:
        print("  mem_read(eff) failed:", e)

cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=0x02151F94, end=0x02151F94)
st = cpu.run(max_ins=714200)
print(st["instructions"], st["pc"], st["stop_reason"])
