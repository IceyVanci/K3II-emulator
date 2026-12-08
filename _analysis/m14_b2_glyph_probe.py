
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG = open(r"_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

def dis(a1, a2, label):
    print("=== %s 0x%08X..0x%08X ===" % (label, a1, a2))
    for i in md.disasm(bytes(IMG[a1-BASE:a2-BASE]), a1):
        print("  0x%08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))

def find_start(a):
    # scan backwards for prologue push {..,lr}
    for k in range(0, 0x200, 2):
        off = a - k
        w = struct.unpack_from("<I", IMG, off-BASE)[0]
        if (w & 0xFFFF4000) == 0xE92D4000 and (w & 0x4000):
            return off
    return None

for target in (0x0282A940, 0x0282ACB0):
    s = find_start(target)
    print("candidate prologue before 0x%08X: %s" % (target, ("0x%08X" % s) if s else "none"))
print()
dis(0x0282A940, 0x0282A9C0, "glyph cmd decode")
print()
dis(0x0282ACB0, 0x0282AD40, "draw body")

# who references these addresses as immediates?
print()
for target in (0x0282A940, 0x0282ACB0):
    hits = []
    for a in range(0x02000000, 0x02000000+len(IMG)-4, 4):
        w = struct.unpack_from("<I", IMG, a-BASE)[0]
        if w == target:
            hits.append(a)
    print("literal refs to 0x%08X: %d %s" % (target, len(hits), " ".join("0x%08X"%h for h in hits[:8])))
