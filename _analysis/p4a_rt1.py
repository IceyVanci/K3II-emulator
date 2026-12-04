
import sys, collections, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)

seen = collections.Counter()
codes = collections.Counter()
first_alloc = {"done": False}
log = []

def rd32(uc, a):
    try:
        return struct.unpack("<I", uc.mem_read(a, 4))[0]
    except Exception as e:
        return None

def h(uc, addr, size, user):
    r0 = uc.reg_read(A.UC_ARM_REG_R0)
    r1 = uc.reg_read(A.UC_ARM_REG_R1)
    r2 = uc.reg_read(A.UC_ARM_REG_R2)
    r3 = uc.reg_read(A.UC_ARM_REG_R3)
    lr = uc.reg_read(A.UC_ARM_REG_LR)
    codes[r1] += 1
    if len(log) < 40:
        log.append((cpu.ins, addr, r0, r1, r2, r3, lr))
    if r1 == 0x804D0400 and not first_alloc["done"]:
        first_alloc["done"] = True
        tab_var = rd32(uc, 0x404A7A8C)
        print("== first alloc call at ins %d ==" % cpu.ins)
        print("   r0=%08X r1=%08X r2=%08X r3=%08X lr=%08X" % (r0,r1,r2,r3,lr))
        print("   [0x404A7A8C] = %08X" % (tab_var if tab_var is not None else -1))
        if tab_var:
            for i in range(28):
                print("     slot[%2d] @ %08X = %08X" % (i, tab_var+i*4, rd32(uc, tab_var+i*4) or 0))

cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=0x02544CB8, end=0x02544CB8)
st = cpu.run(max_ins=712000)
print("\nstopped:", {k: st[k] for k in ("instructions","pc","stop_reason","console_chars")})
print("console:", repr(st["console"][:200]))
print("\nsvc sites: %d ; distinct r1 codes: %d" % (sum(codes.values()), len(codes)))
for v, n in codes.most_common(12):
    print("   code %08X  x%d" % (v, n))
print("\nfirst calls:")
for e in log[:15]:
    print("   ins=%7d pc=%08X r0=%08X r1=%08X r2=%08X r3=%08X lr=%08X" % e)
