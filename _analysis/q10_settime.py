
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

def branches_to(target):
    out = []
    for off in range(0, N - 4, 4):
        w = int.from_bytes(img[off:off+4], "little")
        op = w & 0x0F000000
        if op not in (0x0B000000, 0x0A000000):
            continue
        d = w & 0xFFFFFF
        if d & 0x800000:
            d -= 0x1000000
        a = BASE + off
        if ((a + 8) + d*4) & 0xFFFFFFFF == target:
            out.append((a, "bl" if op == 0x0B000000 else "b"))
    return out

for t in (0x0213D560, 0x0213D568, 0x0213D4E0, 0x0213D4F0):
    print("0x%08X <- %s" % (t, [(hex(a), k) for a, k in branches_to(t)][:10]))

print()
print("== around 0x0213D4C0 .. 0x0213D530 ==")
off = 0x0213D4C0 - BASE
for i in md.disasm(img[off:off+0x80], 0x0213D4C0):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
