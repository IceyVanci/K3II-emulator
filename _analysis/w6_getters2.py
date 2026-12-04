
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

print("idx getter      guard_addr  storage_addr")
rows = []
for k, g in enumerate(getters):
    off = g - BASE
    lits = []
    for i in md.disasm(img[off:off+0x30], g):
        if i.mnemonic == "ldr" and "[pc," in i.op_str:
            # parse "#0xNN"
            try:
                imm = int(i.op_str.split("#")[-1].rstrip("]"), 0)
            except Exception:
                continue
            lits.append((i.address + 8 + imm))
        if len(lits) >= 3:
            break
    guard = W(lits[0]) if lits else None
    stor = W(lits[1]) if len(lits) > 1 else None
    rows.append((k, g, guard, stor, lits))
    print("%3d 0x%08X  0x%08X  0x%08X   lits=%s" % (k, g, guard or 0, stor or 0,
          [hex(x) for x in lits[:3]]))
import json
json.dump([{"idx": r[0], "getter": r[1], "guard": r[2], "storage": r[3]} for r in rows],
          open("_analysis/w6_getters.json", "w"), indent=1)
print("saved _analysis/w6_getters.json")
