
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for a in (0x0209CC20, 0x0209CC2C, 0x0209CC68, 0x0209C884):
    w = struct.unpack_from("<I", data, a-BASE)[0]
    ins = list(md.disasm(data[a-BASE:a-BASE+4], a))
    print("%08X  word=%08X  %s %s" % (a, w, ins[0].mnemonic if ins else "?", ins[0].op_str if ins else ""))
