
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail=True; md.skipdata=True
lo, hi = 0x0273D09C, 0x0273D0FC
hits = []
for ins in md.disasm(img, BASE):
    if ins.id == 0: continue
    if ins.mnemonic in ("bl", "b") and ins.operands:
        o = ins.operands[0]
        t = o.imm & 0xFFFFFFFF if hasattr(o, "imm") else None
        if t is not None and lo <= t < hi:
            hits.append((ins.address, t, ins.mnemonic))
print("branches into DSP reporters:", len(hits))
for a, t, m in hits[:12]:
    print("   %-2s @%08X -> %08X" % (m, a, t))
