
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def W(a):
    o = a - BASE
    if 0 <= o <= N - 4:
        return int.from_bytes(img[o:o+4], "little")
    return None

getters = [0x0254BF6C,0x022F6FB0,0x0276B478,0x024FBFE0,0x0277FA4C,0x02513E08,0x0259CC30,
0x0255519C,0x0270D180,0x027362F4,0x022F6BE4,0x027DA470,0x0251BC08,0x022F6CF4,0x02539D08,
0x0273CB54,0x02524518,0x02843F28,0x02544ADC,0x02736198,0x022F6E80,0x024FAE6C,0x0254BB34,
0x02733124,0x022F60E4,0x022F5A90,0x022F6AC8,0x022F54F8,0x022F52E0,0x022F5D8C,0x022F5000,
0x022ED66C,0x0276B33C,0x02785840,0x025D5CBC,0x022ED43C,0x022ED3F0,0x022ED35C]

for g in getters:
    print("== getter 0x%08X ==" % g)
    off = g - BASE
    for i in md.disasm(img[off:off+0x18], g):
        print("   %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
