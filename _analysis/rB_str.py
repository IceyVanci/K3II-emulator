
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
for needle in (b"[AudioC]", b"SetReg", b"AudioC", b"SetReg failed"):
    i = img.find(needle)
    print("%-16s -> %s" % (needle.decode(), ("va 0x%08X" % (BASE+i)) if i >= 0 else "NOT FOUND"))
# UTF-16LE
for needle in (b"[AudioC]".decode().encode("utf-16-le"), b"SetReg".decode().encode("utf-16-le")):
    i = img.find(needle)
    print("utf16 ->", ("va 0x%08X" % (BASE+i)) if i >= 0 else "NOT FOUND")
print()
i = img.find(b"SetReg")
if i >= 0:
    print("context:", repr(img[i-80:i+120]))
