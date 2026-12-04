
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
def u32(a):
    o = a - BASE
    return struct.unpack_from("<I", data, o)[0] if 0 <= o <= len(data)-4 else None

print("=== 0x020D5240..0x020D5360 逐字（4 字一行） ===")
a = 0x020D5240
for row in range(0, (0x020D5360-0x020D5240)//16):
    base = a + row*16
    ws = [u32(base+4*k) for k in range(4)]
    print("%08X: %s" % (base, "  ".join("%08X" % (w or 0) for w in ws)))
print()

print("=== 作为 12 字节描述符解读（start..end 区间猜测） ===")
for s in (0x020D5240, 0x020D529C, 0x020D52A8, 0x020D52B4):
    print("-- 起点 %08X --" % s)
    for e in range(5):
        p = s + e*12
        ws = [u32(p+4*k) for k in range(3)]
        print("   %08X: %08X %08X %08X" % (p, ws[0] or 0, ws[1] or 0, ws[2] or 0))
    print()
