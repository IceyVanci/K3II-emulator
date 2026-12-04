
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_OP_REG, CS_OP_IMM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail = True
md.skipdata = True
targets = [(0x0269AA60, 0x0269AAB0, "DPU Com"),
           (0x02518AE0, 0x02518B20, "DPU ACCESS")]
hits = []
n = 0
for ins in md.disasm(img, BASE):
    n += 1
    if ins.id == 0:
        continue
    if ins.mnemonic != "add":
        continue
    ops = ins.operands
    if len(ops) != 3:
        continue
    if ops[1].type == CS_OP_REG and ops[1].reg == 15 and ops[2].type == CS_OP_IMM:
        tgt = (ins.address + 8 + ops[2].imm) & 0xFFFFFFFF
        for lo, hi, name in targets:
            if lo <= tgt < hi:
                hits.append((name, ins.address, tgt))
print("scanned:", n, "hits:", len(hits))
for h in hits:
    print("  %-14s adr@%08X -> %08X" % h)
