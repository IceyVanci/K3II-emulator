
import sys, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
def rd32(uc, a):
    try: return struct.unpack("<I", uc.mem_read(a,4))[0]
    except Exception: return None

cpu = Cpu(img, mode="strict", with_devices=True)
done = {"patched": False}
def h(uc, addr, size, user):
    if done["patched"]: return
    r0 = uc.reg_read(A.UC_ARM_REG_R0)
    blk = [rd32(uc, r0+4*i) for i in range(4)]
    if blk[0] == 2 and blk[1] == 0x3C:
        uc.reg_write(A.UC_ARM_REG_CPSR, uc.reg_read(A.UC_ARM_REG_CPSR) & ~0x40)
        done["patched"] = True
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=0x0212E91C, end=0x0212E91C)
st = cpu.run(max_ins=1200000)
print("stop:", st["instructions"], st["pc"], st["stop_reason"], "console=", repr(st["console"][:120]))
print("last journal records:")
for r in cpu.journal.records[-5:]:
    print("   ", r)
