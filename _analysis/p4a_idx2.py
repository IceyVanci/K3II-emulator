
import sys, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)

def rd32(uc, a):
    try: return struct.unpack("<I", uc.mem_read(a,4))[0]
    except Exception as e: return "ERR"

BASEP = 0x02173958
for r3 in (0xFFFF8028, 0xFFFF804D, 0x4D, 0x28):
    eff = (BASEP + ((r3 << 2) & 0xFFFFFFFF)) & 0xFFFFFFFF
    print("r3=%08X -> eff=%08X" % (r3, eff))
print()
print("image words:")
for a in (0x02173A8C, 0x021539F8, 0x02153E8C, 0x02153C00, 0x02153E24):
    print("  [%08X] = %08X" % (a, struct.unpack_from("<I", img, a-0x02000000)[0]))
print()
watch = {"on": False, "hits": 0}
def h_code(uc, addr, size, user):
    if addr == 0x02151F94:
        r3 = uc.reg_read(A.UC_ARM_REG_R3)
        if r3 == 0xFFFF804D or r3 == 0xFFFF8028:
            watch["on"] = True
            watch["pc"] = cpu.ins
            print("hit 0x02151F94 at ins %d r2=%08X r3=%08X" % (cpu.ins, uc.reg_read(A.UC_ARM_REG_R2), r3))
def h_read(uc, access, address, size, value, user):
    if watch["on"]:
        watch["on"] = False
        print("   MEM_READ addr=%08X size=%d value=%08X" % (address, size, value))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_code, begin=0x02151F94, end=0x02151F94)
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_READ, h_read)
st = cpu.run(max_ins=714500)
print(st["instructions"], st["pc"], st["stop_reason"])
