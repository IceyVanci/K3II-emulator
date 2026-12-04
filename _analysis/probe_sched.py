
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.wait_sites = set()
info = {}
def h(uc, addr, size, user):
    if "r4" not in info:
        info["r4"] = uc.reg_read(A.UC_ARM_REG_R4)
        info["r8"] = uc.reg_read(A.UC_ARM_REG_R8)
        info["fp"] = uc.reg_read(A.UC_ARM_REG_FP)
        info["sp"] = uc.reg_read(A.UC_ARM_REG_SP)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=0x02151A18, end=0x02151A18)
st = cpu.run(max_ins=4000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
print("idle entry:", {k: "0x%08X"%v for k,v in info.items()})
def u32(a):
    try: return int.from_bytes(bytes(cpu.mu.mem_read(a,4)),"little")
    except Exception: return None
r4 = info.get("r4")
if r4:
    print("per-CPU control block @0x%08X:" % r4)
    for i in range(0, 0x20, 4):
        v = u32(r4+i)
        print("   +%02X = %s" % (i, "0x%08X"%v if v is not None else "unmapped"))
    fp = info.get("fp")
    if fp:
        print("fp=0x%08X -> [fp]=%s" % (fp, u32(fp)))
