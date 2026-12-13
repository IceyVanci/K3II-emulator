
import pathlib
ROOT = pathlib.Path(r"F:\gfx100s-emulator\pentax")
img = (ROOT/"_analysis"/"p0_image.bin").read_bytes()
BASE = 0x02000000
for a in (0x020B5320, 0x020B534C, 0x020B5370, 0x020B5390):
    off = a - BASE
    raw = img[off:off+96]
    print("0x%08X: %r" % (a, raw.split(b"\x00")[0]))
