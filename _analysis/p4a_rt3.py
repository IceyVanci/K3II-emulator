
import sys, collections, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)

routes = collections.Counter()
rets = []
alloc_route = {}

def rd32(uc, a):
    try: return struct.unpack("<I", uc.mem_read(a,4))[0]
    except Exception: return None

def h_disp(uc, addr, size, user):
    lr = uc.reg_read(A.UC_ARM_REG_LR)     # handler target
    sp = uc.reg_read(A.UC_ARM_REG_SP)
    code = rd32(uc, sp)
    ip = uc.reg_read(A.UC_ARM_REG_IP)     # = index into table (svc number)
    routes[(ip, code, lr)] += 1
    if code == 0x804D0400:
        alloc_route["ip"] = ip; alloc_route["target"] = lr; alloc_route["ins"] = cpu.ins
        alloc_route["sp"] = sp

def h_ret(uc, addr, size, user):
    r0 = uc.reg_read(A.UC_ARM_REG_R0)
    lr = uc.reg_read(A.UC_ARM_REG_LR)
    if lr == 0x0272CEF4:
        rets.append((cpu.ins, r0))

cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_disp, begin=0x022EC2B8, end=0x022EC2B8)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_ret, begin=0x02544CBC, end=0x02544CBC)
st = cpu.run(max_ins=714500)
print("stopped:", st["instructions"], st["pc"], st["stop_reason"])
print("\n== dispatch routes (svcno, code, target) ==")
for (ip, code, lr), n in routes.most_common(30):
    print("  svc#%2d code=%08X -> %08X   x%d" % (ip, code or 0, lr, n))
print("\nalloc route:", alloc_route)
print("alloc return:", rets)
