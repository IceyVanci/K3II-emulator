
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=len(IMG)-4 else None
for name,a in [("0x024F4B44 的字面量",0x024F4B4C-0xf4c),("0x024F4B60 的字面量",0x024F4B68-0xf78),
               ("0x024F4B10 的字面量",0x024F4B18-0xf00)]:
    print("%s @0x%08X = 0x%08X"%(name,a,img32(a) or 0))
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
tbl=img32(0x024F4B68-0xf78)
print("")
print("层描述表基址 = 0x%08X，前 4 个 0x20 字节条目："%tbl)
for i in range(4):
    a=tbl+i*0x20
    vals=[u32(a+j*4) or 0 for j in range(8)]
    print("   [%d] @0x%08X: %s"%(i,a," ".join("%08X"%v for v in vals)))
