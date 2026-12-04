
import sys, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    return "\n".join(out)

cpu = Cpu(img, mode="strict", with_devices=True)
cpu.irq_period, cpu.irq_number, cpu.irq_start = 4000, 5, 655000
trace = []
armed=[False]
def hook(uc, addr, size, user):
    g = lambda n: uc.reg_read(getattr(A, "UC_ARM_REG_"+n))
    if addr == 0x02151BFC and not armed[0]:
        armed[0]=True
        trace.append(("AT-DISPATCH", addr, g("R0"), g("R1")))
    elif armed[0] and len(trace) < 30:
        trace.append(( "", addr, g("R0"), g("R1")))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=0x02151BFC, end=0x02151BFC)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=0x02151C00, end=0x02151C80)
st = cpu.run(max_ins=680000)
print("irq:", st["irq"])
def u32(a):
    try: return int.from_bytes(bytes(cpu.mu.mem_read(a,4)),"little")
    except Exception: return None
print("[0x02152214] =", "0x%08X"%u32(0x02152214) if u32(0x02152214) else None)
for a in (0x02152218, 0x0215221C, 0x02152220, 0x02152224):
    v = u32(a); print("  [%08X] = %s" % (a, "0x%08X"%v if v is not None else "unmapped"))
tb = u32(0x02152224)
if tb:
    print("2nd-level table base = 0x%08X" % tb)
    e = tb + 0x25*64
    print("entry[0x25] @0x%08X:" % e)
    for i in range(0, 16):
        v = u32(e + i*4)
        print("   +%02X = %s" % (i*4, "0x%08X"%v if v is not None else "unmapped"))
for t in trace[:16]:
    print("  %-13s pc=%08X r0=%08X r1=%08X" % t)
print()
print("=== 0x02151BFC .. ===")
print(dis(0x02151BFC, 22))
