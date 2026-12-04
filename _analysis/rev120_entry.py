
"""找主序列 0x0202xxxx 的入口：谁引用 0x02020000-0x02024000 区间？"""
import sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")

hits=collections.Counter()
where={}
for target in range(0x02020000, 0x0202A000, 4):
    pat=struct.pack("<I",target); k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        w=BASE+j
        hits[target]+=1
        where.setdefault(target,[]).append(w)
        k=j+1
print("被引用的主序列地址: %d 个"%len(hits))
for t,n in hits.most_common(12):
    print("   0x%08X x%d  引用点: %s"%(t,n,[("0x%08X"%x) for x in where[t][:5]]))
print("")
# 被引用次数最多的目标，看引用点是不是代码（是否是 vtable 表）
