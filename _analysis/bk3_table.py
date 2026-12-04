
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
lit=0x022EC314
p=img32(lit)
print("0x%08X 里的字面量 = 0x%08X"%(lit,p or 0))
tab=p
print("表指针所在地址 0x%08X = 0x%08X"%(tab,img32(tab) or 0))
base=img32(tab)
print("表基址 = 0x%08X"%(base or 0))
if base:
    for k in range(4,0x1c):
        v=img32(base+k*4)
        mark="  <<< svc #6" if k==6 else ""
        print("   [%2d] 0x%08X%s"%(k,v or 0,mark))
