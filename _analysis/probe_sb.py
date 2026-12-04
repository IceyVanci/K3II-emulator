
import sys, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
hits = []
def hook(uc, addr, size, user):
    g = lambda n: uc.reg_read(getattr(A, "UC_ARM_REG_"+n))
    hits.append((cpu.ins, g("R0"), g("R5"), g("R7"), g("SB"), g("R4")))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=0x0213BB44, end=0x0213BB44)
st = cpu.run(entry=0x02000200, max_ins=800000)
print("ins", st["instructions"], st["stop_reason"])
print("hits", len(hits))
for h in hits[:6]: print("   ins=%d r0=%08X r5=%08X r7=%08X sb=%08X r4=%08X" % h)
print("  ...")
for h in hits[-6:]: print("   ins=%d r0=%08X r5=%08X r7=%08X sb=%08X r4=%08X" % h)
def dump(addr, n):
    try:
        b = bytes(cpu.mu.mem_read(addr, n))
        return " ".join("%08X" % struct.unpack_from("<I", b, i)[0] for i in range(0, n, 4))
    except Exception as e:
        return "ERR %s" % e
print("sb struct 0x4030822C:", dump(0x4030822C, 0x40))
print("hb struct 0x40308D40:", dump(0x40308D40, 0x30))
