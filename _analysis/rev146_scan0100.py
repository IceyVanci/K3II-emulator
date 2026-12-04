
"""单遍扫描：镜像里处于 0x01000000-0x01030000 的 32 位字。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import array
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
a=array.array("I")
a.frombytes(IMG[:len(IMG)//4*4])
pages=collections.Counter(); samples=[]; total=0
for i,v in enumerate(a):
    if 0x01000000 <= v < 0x01030000:
        total+=1
        pages[(v>>12)<<12]+=1
        if len(samples)<12: samples.append((BASE+i*4, v))
print("处于 0x01000000-0x01030000 的字: %d 个（共扫描 %d 字）"%(total,len(a)))
for w,v in samples: print("   0x%08X -> 0x%08X"%(w,v))
print("")
print("目标页分布:", [("0x%08X"%p,n) for p,n in sorted(pages.items())][:14])
