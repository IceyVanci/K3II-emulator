
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
# 找 "[Err][AudioC]" 的起始 VA
i = img.find(b"[Err][AudioC]")
va = BASE + i
print("[Err][AudioC] at 0x%08X" % va)
tb = struct.pack("<I", va)
refs, k = [], 0
while True:
    k = img.find(tb, k)
    if k < 0: break
    refs.append(BASE + k); k += 1
print("literal refs:", [hex(x) for x in refs])
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for r in refs[:2]:
    print("--- 0x%08X (code before) ---" % r)
    lo = r - 0x40
    for ins in md.disasm(img[lo-BASE:lo-BASE+0x48], lo):
        print("   %08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
# 也找 "[Err][AudioC]" 被引用的代码（有时是 ldr 后用字符串起点）
print()
print("near string:", repr(img[i-8:i+44]))
