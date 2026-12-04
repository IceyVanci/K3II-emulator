
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)

def branches_to(target):
    bl, b = [], []
    for off in range(0, N - 4, 4):
        w = int.from_bytes(img[off:off+4], "little")
        top = w & 0xFF000000
        if top not in (0xEB000000, 0xEA000000):
            continue
        d = w & 0xFFFFFF
        if d & 0x800000:
            d -= 0x1000000
        t = ((BASE + off + 8) + d*4) & 0xFFFFFFFF
        if t == target:
            (bl if top == 0xEB000000 else b).append(BASE + off)
    return bl, b

for t in (0x026C2C94, 0x026C2C00, 0x026C2540):
    bl, b = branches_to(t)
    print("0x%08X  bl=%s  b=%s" % (t, [hex(x) for x in bl][:6], [hex(x) for x in b][:6]))

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print()
print("== 0x026C2C70 .. 0x026C2CC0 (tail call into display init) ==")
off = 0x026C2C70 - BASE
for i in md.disasm(img[off:off+0x50], 0x026C2C70):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
