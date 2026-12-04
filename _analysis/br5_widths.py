
"""找字形宽度表：连续字节都落在 3..24 范围的长游程（位图字体宽度表的特征）。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
runs=[]
i=0; n=len(IMG)
while i<n:
    b=IMG[i]
    if 3<=b<=24:
        j=i
        while j<n and 3<=IMG[j]<=24: j+=1
        if j-i>=128: runs.append((i,j-i))
        i=j
    else:
        i+=1
print("候选宽度表（长>=128 且字节全在 3..24）：%d 段"%len(runs))
for o,l in sorted(runs,key=lambda x:-x[1])[:15]:
    print("   0x%08X  len=%d  前32字节: %s"%(BASE+o,l,IMG[o:o+32].hex()))
