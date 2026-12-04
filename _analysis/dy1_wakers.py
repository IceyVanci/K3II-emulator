
"""找"唤醒等待者"的实现：把等待链上的任务逐个 0x0213F068 唤醒。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
tgt=0x0213F068
hits=[]
for a in range(BASE,BASE+N-4,4):
    w=struct.unpack_from("<I",IMG,a-BASE)[0]
    if (w & 0xFF000000)!=0xEB000000: continue
    off=w & 0xFFFFFF
    if off & 0x800000: off -= 0x1000000
    if a+8+off*4==tgt: hits.append(a)
print("调用 0x0213F068（make-ready）的点：%d 个"%len(hits))
for h in hits[:20]:
    print("   0x%08X"%h)
