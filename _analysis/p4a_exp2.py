
import sys, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()

def rd32(uc, a):
    try: return struct.unpack("<I", uc.mem_read(a,4))[0]
    except Exception: return None

def run(patch, max_ins, label):
    cpu = Cpu(img, mode="strict", with_devices=True)
    info = {}
    def h_handler(uc, addr, size, user):
        if not patch or info.get("patched"): return
        r0 = uc.reg_read(A.UC_ARM_REG_R0)
        blk = [rd32(uc, r0+4*i) for i in range(4)]
        if blk[0] == 2 and blk[1] == 0x3C:
            c = uc.reg_read(A.UC_ARM_REG_CPSR)
            uc.reg_write(A.UC_ARM_REG_CPSR, c & ~0x40)
            info["patched"] = True
            info["cpsr_at_entry"] = c
    def h_ret(uc, addr, size, user):
        if info.get("patched") is None: return
        if "svc_r0" not in info:
            info["svc_r0"] = uc.reg_read(A.UC_ARM_REG_R0)
    def h_caller(uc, addr, size, user):
        info["caller_r0"] = uc.reg_read(A.UC_ARM_REG_R0)
        info["out"] = rd32(uc, 0x40A0DDA8)
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_handler, begin=0x0212E91C, end=0x0212E91C)
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_ret, begin=0x02151FA0, end=0x02151FA0)
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_caller, begin=0x026EFCA4, end=0x026EFCA4)
    st = cpu.run(max_ins=max_ins)
    print("=== %s (patch=%s) ===" % (label, patch))
    for k, v in info.items():
        print("   %-14s %s" % (k, ("%08X"%v) if isinstance(v,int) else v))
    print("   instructions %d pc %s stop %s" % (st["instructions"], st["pc"], st["stop_reason"]))
    print("   console %r" % st["console"][:160])
    print("   exceptions %s" % st["exceptions"]["counts"])
    print()

run(False, 800000, "baseline")
run(True, 800000, "F=0 at handler entry (isolated)")
run(True, 3000000, "F=0 isolated, longer")
