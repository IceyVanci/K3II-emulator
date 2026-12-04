
import sys, struct
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.skipdata = True
targets = [(0x0269AA70, 0x0269AAA8, "DPU Com"),
           (0x02518AF0, 0x02518B10, "DPU ACCESS conflict")]
hits = []
n = 0
for ins in md.disasm(img, BASE):
    n += 1
    if ins.id == 0:
        continue
    if ins.mnemonic == "add" and len(ins.operands) == 3:
        ops = ins.operands
        # add rX, pc, #imm
        try:
            if ops[1].type == 2 and ops[1].reg == 15 and ops[2].type == 2:
                tgt = (ins.address + 8 + ops[2].imm) & 0xFFFFFFFF
                for lo, hi, name in targets:
                    if lo <= tgt < hi:
                        hits.append((name, ins.address, tgt))
        except Exception:
            pass
print("instructions scanned:", n)
for h in hits:
    print("  %-24s adr@%08X -> %08X" % h)
