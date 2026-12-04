
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail=True; md.skipdata=True
targets = {0x022EC348, 0x022EC3A4}
hits = []
for ins in md.disasm(img, BASE):
    if ins.id == 0: continue
    if ins.mnemonic in ("bl","b") and ins.operands:
        o = ins.operands[0]
        if hasattr(o, "imm") and (o.imm & 0xFFFFFFFF) in targets:
            hits.append((ins.mnemonic, ins.address, o.imm & 0xFFFFFFFF))
print("branches to DSP dispatcher/entry:", len(hits))
for h in hits[:12]:
    print("   %-2s @%08X -> %08X" % h)
