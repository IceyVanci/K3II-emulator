
"""dk4: 转储开关名串簇 0x0285E000..0x0285FE00，并找出引用这些串地址的指针表。"""
import sys, os, struct, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
def rd32(a):
    o = a - BASE
    return struct.unpack_from("<I", data, o)[0] if 0 <= o <= len(data)-4 else None

# --- 1. 串簇 ---
start, end = 0x0285E000, 0x0285FE00
seg = data[start-BASE:end-BASE]
print("=== 0x%08X..0x%08X 内的可打印串（>=4，以 \\0 结尾或截断）===" % (start, end))
for m in re.finditer(rb"[\x20-\x7e]{4,}", seg):
    a = start + m.start()
    print("%08X  %r" % (a, m.group().decode("ascii")))
