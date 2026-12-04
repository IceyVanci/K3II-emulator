
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
def u32(a):
    o = a - BASE
    return struct.unpack_from("<I", data, o)[0] if 0 <= o <= len(data)-4 else None

SRC = 0x020DA31C
N = 0x944
print("=== 镜像 0x%08X 起 0x%X 字节（C-Core 搬到 0x40006000）前 0x120 字节 ===" % (SRC, N))
for row in range(0, 0x120//16):
    a = SRC + row*16
    print("%08X: %s" % (a, "  ".join("%08X" % (u32(a+4*k) or 0) for k in range(4))))
print()
print("=== 该块内出现的 0xF........、0x4........ 字面量（前 60 个） ===")
c = 0
for off in range(0, N-4, 4):
    v = u32(SRC+off) or 0
    if 0xFF000000 <= v <= 0xFFFFFFFF or 0x40000000 <= v < 0x40120000:
        print("   块内 +0x%04X (镜像 %08X) = %08X" % (off, SRC+off, v)); c += 1
        if c >= 60: break
print("   ..." if c else "   (无)")
