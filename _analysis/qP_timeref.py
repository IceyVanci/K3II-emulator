
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

for tgt in (0x403081E0, 0x403081E8):
    tb = struct.pack("<I", tgt)
    refs, i = [], 0
    while True:
        i = img.find(tb, i)
        if i < 0: break
        refs.append(BASE + i)
        i += 1
    print("literal refs to 0x%08X: %s" % (tgt, [hex(r) for r in refs]))
    # 对每个引用，看看它前面 8 条指令
    for r in refs[:6]:
        print("   --- ref at 0x%08X, code before:" % r)
        lo = r - 0x28
        off = lo - BASE
        for k in md.disasm(img[off:off+0x28], lo):
            print("       %08X  %-8s %s" % (k.address, k.mnemonic, k.op_str))
