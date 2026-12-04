
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
TGT = 0x0213E97C
sites = []
for off in range(0, N - 4, 4):
    w = int.from_bytes(img[off:off+4], "little")
    op = w & 0x0F000000
    if op != 0x0B000000:
        continue
    d = w & 0xFFFFFF
    if d & 0x800000: d -= 0x1000000
    a = BASE + off
    if ((a + 8) + d*4) & 0xFFFFFFFF == TGT:
        sites.append(a)
print("callers of 0x%08X: %d" % (TGT, len(sites)))
import collections
vals = collections.Counter()
for s in sites[:40]:
    lo = s - 0x18
    prev = []
    for i in md.disasm(img[lo-BASE:lo-BASE+0x18], lo):
        prev.append((i.mnemonic, i.op_str))
    r0 = None
    for m, o in reversed(prev):
        if m == "mov" and o.startswith("r0, #"):
            r0 = o.split("#")[-1]
            break
    vals[r0] += 1
print("r0 immediate before the call:", vals.most_common(10))
print("sample sites (first 8):", [hex(x) for x in sites[:8]])
