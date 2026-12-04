
import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a):
    o=a-BASE
    return int.from_bytes(IMG[o:o+4],"little") if 0<=o<=len(IMG)-4 else None
print("=== 0x021539C0 附近的表 ===")
for a in range(0x021539C0, 0x02153A40, 4):
    v=u32(a)
    tag=""
    if v is not None and 0x02000000<=v<0x03000000:
        tag="  <- 代码 0x%08X"%v
    print("  0x%08X: 0x%08X%s" % (a, v if v is not None else 0, tag))
