
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_OP_IMM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail = True
md.skipdata = True
want = {0xAA7C: "DPU Com TIMEOUT lo", 0x0269: "DPU hi", 0x8AF8: "DPU ACCESS lo", 0x0251: "DPU ACCESS hi",
        0x6164: "Lvds lo", 0x024C: "Lvds hi"}
hits = []
for ins in md.disasm(img, BASE):
    if ins.id == 0:
        continue
    if ins.mnemonic in ("movw", "movt") and len(ins.operands) >= 2:
        o = ins.operands[1]
        if o.type == CS_OP_IMM:
            k = o.imm & 0xFFFF
            if k in want:
                hits.append((ins.mnemonic, hex(k), ins.address, want[k]))
print("hits:", len(hits))
for h in hits[:20]:
    print("  %-5s #%-6s @%08X  %s" % h)
