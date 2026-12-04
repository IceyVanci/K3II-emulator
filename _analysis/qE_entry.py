
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
start = 0x022E7B38
print("== INIT entry 0x%08X ==" % start)
off = start - BASE
n = 0
calls = []
for i in md.disasm(img[off:off+0x400], start):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
    if i.mnemonic in ("bl", "b") and i.op_str.startswith("#0x"):
        calls.append((i.address, i.mnemonic, i.op_str))
    n += 1
    if n >= 70:
        break
print()
print("branches seen:", len(calls))
