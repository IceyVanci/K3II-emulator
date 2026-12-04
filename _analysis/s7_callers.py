
import sys
sys.path.insert(0,".")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
T={0x02120BFC:"spin-A",0x02120B84:"spin-B",0x02120B60:"spin-C"}
res={k:[] for k in T}
for i in range(len(IMG)//4):
    w=int.from_bytes(IMG[i*4:i*4+4],"little")
    if (w & 0x0F000000)!=0x0B000000: continue
    a=BASE+i*4
    d=w & 0xFFFFFF
    if d & 0x800000: d-=0x1000000
    tgt=(a+8+d*4)&0xFFFFFFFF
    if tgt in res: res[tgt].append(a)
for t,pts in res.items():
    print("%s 0x%08X 的调用点 %d 个:" % (T[t], t, len(pts)))
    for p in pts: print("     0x%08X" % p)
print()
# 0x02120BFC 所在函数附近还有谁用 0x40308020？看 0x2120C74 起的函数
import struct
def u32(a):
    o=a-BASE
    return int.from_bytes(IMG[o:o+4],"little") if 0<=o<=len(IMG)-4 else None
print("0x40308020 = %d（当前应被谁写？）" % 0)
