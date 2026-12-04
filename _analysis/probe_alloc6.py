
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
ev = []
def mk(tag):
    def h(uc, addr, size, user):
        g = lambda n: uc.reg_read(getattr(A, "UC_ARM_REG_"+n))
        ev.append((tag, cpu.ins, addr, g("R4"), g("R6"), g("R7"), g("R8"), g("CPSR")))
    return h
for a, t in ((0x0212E91C,"ALLOC"), (0x0212E99C,"after-lock"), (0x0212E9BC,"tst"), (0x0212E9C4,"FAIL"), (0x0212E9D0,"next")):
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, mk(t), begin=a, end=a)
st = cpu.run(max_ins=760000)
for e in ev[:12]:
    print("  %-11s ins=%-7d pc=%08X r4=%08X r6=%08X r7=%08X r8=%08X cpsr=%08X" % e)
print("total", len(ev))
# inspect region struct
def u32(a):
    try: return int.from_bytes(bytes(cpu.mu.mem_read(a,4)),"little")
    except Exception: return None
if ev:
    r6 = ev[0][4] if ev[0][0]=="ALLOC" else None
print()
import struct
# region struct = r6; dump from last known r6
last = [e for e in ev if e[0]=="tst"]
if last:
    r6 = last[-1][4]
    print("region struct @0x%08X:" % r6)
    for i in range(0, 0x34, 4):
        print("   +%02X = %s" % (i, "0x%08X"%u32(r6+i) if u32(r6+i) is not None else "unmapped"))
