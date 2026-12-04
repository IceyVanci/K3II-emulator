
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

for tgt in (0x022F3524, 0x022F3500, 0x022F3520):
    tb = struct.pack("<I", tgt)
    refs, i = [], 0
    while True:
        i = img.find(tb, i)
        if i < 0: break
        refs.append(BASE + i)
        i += 1
    print("literal 0x%08X refs: %s" % (tgt, [hex(r) for r in refs]))

# 更可靠：找所有会写到 0x022F3524 附近的形式——搜索 add rX, rY, #imm 组合太难，
# 改为看 intmap 里 slot 基址是怎么算出来的：直接找 0x022F3524 - 0x20 = 0x022F3504
for tgt in (0x022F3504, 0x022F34E4, 0x022F2F24):
    tb = struct.pack("<I", tgt)
    refs, i = [], 0
    while True:
        i = img.find(tb, i)
        if i < 0: break
        refs.append(BASE + i)
        i += 1
    print("literal 0x%08X refs: %s" % (tgt, [hex(r) for r in refs]))
