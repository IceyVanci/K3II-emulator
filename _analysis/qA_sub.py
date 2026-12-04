
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)

def branches_to(target):
    bl, b = [], []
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
            (bl if op == 0x0B000000 else b).append(a)
    return bl, b

for t in (0x027DB350, 0x0270BF3C):
    bl, b = branches_to(t)
    print("0x%08X  bl(%d)=%s  b(%d)=%s" % (t, len(bl), [hex(x) for x in bl][:10],
                                           len(b), [hex(x) for x in b][:10]))

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    print("== 0x%08X ==" % start)
    off = start - BASE
    for i in md.disasm(img[off:off+n*4], start):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
dis(0x0270BF20, 20)

# literal at 0x027DB36C
print("literal [0x027DB36C] = 0x%08X" % int.from_bytes(img[0x027DB36C-BASE:0x027DB36C-BASE+4], "little"))
