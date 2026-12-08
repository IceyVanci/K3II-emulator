
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG = open(r"_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(IMG)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

def dis(a1, a2, label):
    print("=== %s 0x%08X..0x%08X ===" % (label, a1, a2))
    for i in md.disasm(bytes(IMG[a1-BASE:a2-BASE]), a1):
        print("  0x%08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))

dis(0x0282AC54, 0x0282ACB8, "draw_string head")

# scan for bl targets (relative) pointing at our 3 addresses
targets = {0x0282A940:"glyph_blit", 0x0282AC54:"draw_string", 0x0282ACB0:"draw_body"}
hits = {t:[] for t in targets}
for a in range(0x02000000, 0x02000000+N-4, 4):
    w = struct.unpack_from("<I", IMG, a-BASE)[0]
    if (w & 0xFF000000) == 0xEB000000:
        imm = w & 0xFFFFFF
        if imm & 0x800000: imm -= 0x1000000
        tgt = a + 8 + imm*4
        if tgt in targets:
            hits[tgt].append(a)
print()
for t,name in targets.items():
    hs = hits[t]
    print("bl -> 0x%08X (%s): %d callers" % (t, name, len(hs)))
    for h in hs[:12]:
        print("     0x%08X" % h)
