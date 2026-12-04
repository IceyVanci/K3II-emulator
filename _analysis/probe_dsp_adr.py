
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_OP_REG, CS_OP_IMM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail=True; md.skipdata=True
lo, hi = 0x0273D128, 0x0273D1C0
hits = []
for ins in md.disasm(img, BASE):
    if ins.id == 0: continue
    if ins.mnemonic == "add" and len(ins.operands) == 3:
        ops = ins.operands
        if ops[1].type == CS_OP_REG and ops[1].reg == 15 and ops[2].type == CS_OP_IMM:
            t = (ins.address + 8 + ops[2].imm) & 0xFFFFFFFF
            if lo <= t < hi:
                hits.append((ins.address, t))
print("ADR hits into DSP strings:", len(hits))
for a, t in hits[:12]:
    print("   adr@%08X -> %08X" % (a, t))
