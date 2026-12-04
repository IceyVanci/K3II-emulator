
import struct
from array import array
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
words = array("I"); words.frombytes(img[:len(img)//4*4])
import sys
if sys.byteorder != "little": words.byteswap()
N = len(words)
TARGETS = {0x0270728C: "getPin(n)", 0x02707220: "registerPin(n,obj)"}
hits = []
for i in range(N):
    w = words[i]
    if (w & 0x0F000000) != 0x0B000000: continue
    imm = w & 0x00FFFFFF
    if imm & 0x00800000: imm -= 0x01000000
    a = BASE + 4*i
    t = a + 8 + (imm << 2)
    if t in TARGETS: hits.append((a, t))
print("call sites: %d" % len(hits))
res = []
for a, t in hits:
    # look back up to 8 instructions for 'mov r1,#imm'
    lo = max(BASE, a - 0x20)
    n = None
    for ins in md.disasm(img[lo-BASE:a-BASE+4], lo):
        if ins.address >= a: break
        if ins.mnemonic == "mov" and ins.op_str.startswith("r1, #"):
            try: n = int(ins.op_str.split("#")[1], 0)
            except Exception: n = None
    res.append((a, t, n))
from collections import Counter
nums = Counter(n for a,t,n in res if n is not None)
print("distinct pin numbers passed: %d" % len(nums))
print("pin numbers (number: count):")
items = sorted(nums.items())
for i in range(0, len(items), 10):
    print("   " + "  ".join("%3d:%d" % (k,v) for k,v in items[i:i+10]))
print()
print("sample call sites with number:")
for a, t, n in res[:12]:
    print("   0x%08X  %-16s n=%s" % (a, TARGETS[t], n))
