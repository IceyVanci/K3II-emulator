
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
needle = b"[Err][AudioC]SetReg()"
i = img.find(needle)
print("string at file off 0x%X -> va 0x%08X" % (i, BASE + i))
s = img[i-64:i+96]
print(repr(s))
# 找引用该地址的字面量
va = BASE + i
tb = struct.pack("<I", va)
refs, k = [], 0
while True:
    k = img.find(tb, k)
    if k < 0: break
    refs.append(BASE + k); k += 1
print("literal refs to string:", [hex(x) for x in refs])
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for r in refs[:3]:
    print("--- code before 0x%08X ---" % r)
    lo = r - 0x30
    for ins in md.disasm(img[lo-BASE:lo-BASE+0x34], lo):
        print("   %08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
