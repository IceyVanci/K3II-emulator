
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail = False

TARGETS = {0x02026C48: "register_slot", 0x02026B80: "register_wrap", 0x02026CB0: "get_resource",
           0x02026C00: "registry", 0x02021540: "memcpy_", 0x02021568: "memset_"}
hits = {k: [] for k in TARGETS}
# 只扫 ARM 编码的 bl/b 指令：0xEBxxxxxx (bl)
for off in range(0, len(data)-4, 4):
    w = struct.unpack_from("<I", data, off)[0]
    if (w & 0xFF000000) == 0xEB000000:
        imm = w & 0x00FFFFFF
        if imm & 0x00800000: imm -= 0x01000000
        tgt = (off + BASE) + 8 + imm*4
        if tgt in hits:
            hits[tgt].append(off + BASE)
for t, name in TARGETS.items():
    print("%-14s 0x%08X  调用点 %d 个: %s" % (name, t, len(hits[t]),
          " ".join("%08X" % a for a in hits[t][:24])))
