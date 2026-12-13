
import pathlib
ROOT = pathlib.Path(r"F:\gfx100s-emulator\pentax")
img = (ROOT/"_analysis"/"p0_image.bin").read_bytes()
BASE = 0x02000000
import re
for m in re.finditer(rb"Fatal", img):
    off = m.start()
    a = BASE + off
    s = img[off-8:off+72].split(b"\x00")[0]
    print("0x%08X ctx=%r" % (a, img[off:off+72].split(b"\x00")[0]))
print("---- PC- strings ----")
for m in re.finditer(rb"before PC-", img):
    off = m.start()
    print("0x%08X %r" % (BASE+off, img[off-40:off+40].split(b"\x00")[-1]))
