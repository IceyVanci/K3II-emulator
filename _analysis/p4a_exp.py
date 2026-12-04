
import sys, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()

def rd32(uc, a):
    try: return struct.unpack("<I", uc.mem_read(a,4))[0]
    except Exception: return None

def experiment(patch_f, max_ins=730000):
    cpu = Cpu(img, mode="strict", with_devices=True)
    out = {}
    def h_after_msr(uc, addr, size, user):
        if patch_f:
            c = uc.reg_read(A.UC_ARM_REG_CPSR)
            uc.reg_write(A.UC_ARM_REG_CPSR, c & ~0x40)
    def h_svc(uc, addr, size, user):
        r0 = uc.reg_read(A.UC_ARM_REG_R0)
        if r0 == 0x40A0DD90:
            out["args"] = [rd32(uc, r0+4*i) for i in range(4)]
    def h_ret(uc, addr, size, user):
        if uc.reg_read(A.UC_ARM_REG_LR) == 0x0272CEF4:
            out["svc_r0"] = uc.reg_read(A.UC_ARM_REG_R0)
    def h_caller(uc, addr, size, user):
        out["caller_r0"] = uc.reg_read(A.UC_ARM_REG_R0)
        out["outslot"] = rd32(uc, 0x40A0DD88)
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_after_msr, begin=0x02151EE8, end=0x02151EE8)
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_svc, begin=0x02544CB8, end=0x02544CB8)
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_ret, begin=0x02544CBC, end=0x02544CBC)
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_caller, begin=0x026EFCA4, end=0x026EFCA4)
    st = cpu.run(max_ins=max_ins)
    out["stop"] = (st["instructions"], st["pc"], st["stop_reason"])
    out["console"] = st["console"][:200]
    return out

for patch in (False, True):
    o = experiment(patch)
    print("=== patch F=0 after msr: %s ===" % patch)
    for k in ("args","svc_r0","caller_r0","outslot","stop","console"):
        if k in o:
            v = o[k]
            if isinstance(v, list): v = " ".join("%08X"%x for x in v)
            print("   %-10s %s" % (k, v))
    print()
