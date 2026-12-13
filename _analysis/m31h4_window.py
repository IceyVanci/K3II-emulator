
import pathlib
ROOT = pathlib.Path(r"F:\gfx100s-emulator\pentax")
img = (ROOT/"_analysis"/"p0_image.bin").read_bytes()
BASE = 0x02000000
def s(a, n=64):
    off = a - BASE
    raw = img[off:off+n]
    print("0x%08X (%d): %r" % (a, off, raw))
for a in (0x020B52F0, 0x020B5300, 0x020B530D, 0x020B5310, 0x020B5320, 0x020B532E, 0x020B5335, 0x020B534C):
    s(a, 56)
# 也看看 m28e 脚本读了什么
