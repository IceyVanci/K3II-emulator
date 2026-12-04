
import sys, struct, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)

cpsr_svc = collections.Counter()
first_f = {"prev": None, "pc": None, "ins": None}
last_ins = {"prev": 0}

def rd32(uc, a):
    try: return struct.unpack("<I", uc.mem_read(a,4))[0]
    except Exception: return None

def h_svc(uc, addr, size, user):
    cpsr = uc.reg_read(A.UC_ARM_REG_CPSR)
    cpsr_svc[cpsr] += 1

def h_all(uc, addr, size, user):
    if first_f["pc"] is None:
        c = uc.reg_read(A.UC_ARM_REG_CPSR)
        if c & 0x40:
            first_f["pc"] = addr; first_f["ins"] = cpu.ins; first_f["prev"] = last_ins["prev"]
    last_ins["prev"] = addr

cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_svc, begin=0x02544CB8, end=0x02544CB8)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_all)
st = cpu.run(max_ins=714500)
print("stop", st["instructions"], st["pc"], st["stop_reason"])
print("\nCPSR at svc #6 instruction (top 10):")
for c, n in cpsr_svc.most_common(10):
    print("   %08X x%d   (F=%d I=%d A=%d mode=%02X)" % (c, n, (c>>6)&1, (c>>7)&1, (c>>8)&1, c&0x1f))
print("\nfirst F=1 at pc %s ins %s (prev pc %s)" % (hex(first_f["pc"]) if first_f["pc"] else None, first_f["ins"], hex(first_f["prev"]) if first_f["prev"] else None))
# region table
p = rd32(cpu.mu, 0x0212E1FC)
print("\n[0x0212E1FC] =", hex(p) if p else p)
if p:
    print("   count =", rd32(cpu.mu, p), " table =", hex(rd32(cpu.mu, p+4) or 0))
    base = rd32(cpu.mu, p+4)
    for r in range(1, 11):
        d = base + 52*(r-1)
        words = [rd32(cpu.mu, d+4*k) for k in range(13)]
        print("   region %2d @ %08X: %s" % (r, d, " ".join("%08X"%w for w in words)))
