
"""dk7: 找引用开关名串 0x0285F0xx 的指针表 / 代码点，并反汇编 CSwitchTestMode 附近。"""
import sys, os, struct, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
def rd32(a):
    o = a - BASE
    return struct.unpack_from("<I", data, o)[0] if 0 <= o <= len(data)-4 else None

# --- 1. 全镜像扫描：哪些 4 字节等于指向 0x0285F000..0x0285F900 区的指针 ---
print("=== 指向 0x0285F000..0x0285F900 的 4 字节单元（前 80 个）===")
hits = []
for off in range(0, len(data) - 4, 4):
    v = struct.unpack_from("<I", data, off)[0]
    if 0x0285F000 <= v < 0x0285F900:
        hits.append((off + BASE, v))
for a, v in hits[:80]:
    o = v - BASE
    s = data[o:o+20].split(b"\x00")[0]
    print("%08X -> %08X  %r" % (a, v, s[:20]))
print("total:", len(hits))
