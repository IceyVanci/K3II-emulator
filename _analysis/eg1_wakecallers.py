
"""找调用唤醒 API 0x0213EBA4 / 另一个唤醒函数 的点，定位"信号生产者"。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def callers(tgt):
    out=[]
    for a in range(BASE,BASE+N-4,4):
        w=struct.unpack_from("<I",IMG,a-BASE)[0]
        if (w & 0xFF000000)!=0xEB000000: continue
        off=w & 0xFFFFFF
        if off & 0x800000: off -= 0x1000000
        if a+8+off*4==tgt: out.append(a)
    return out
for tgt,name in [(0x0213EBA4,"唤醒A"),(0x0213EC94,"唤醒B"),(0x0213EB40,"阻塞/其它")]:
    c=callers(tgt)
    print("%s 0x%08X 被调用 %d 处: %s"%(name,tgt,len(c),", ".join("0x%08X"%x for x in c[:8])))
