
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
cpu = Cpu(img, mode="strict", with_devices=True)
ev = []
def h(uc, addr, size, user):
    g = lambda n: uc.reg_read(getattr(A, "UC_ARM_REG_"+n))
    ev.append((cpu.ins, addr, g("R0"), g("R1"), g("R2"), g("R3"), g("LR")))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=0x0272CED8, end=0x0272CED8)
st = cpu.run(max_ins=760000)
print("ins", st["instructions"], "hits", len(ev))
for e in ev[:10]:
    print("  ins=%-7d pc=%08X r0=%08X r1=%08X r2=%08X r3=%08X lr=%08X" % e)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    return "\n".join(out)
print()
print("=== 0x0272CED8 ===")
print(dis(0x0272CED8, 34))
