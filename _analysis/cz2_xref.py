
"""找指向 UI 字符串区 0x02A78700-0x02A78C00 的指针，定位画界面的代码。"""
import sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
LO,HI=0x02A78700,0x02A78C00
hits=[]
for a in range(BASE,BASE+N-4,4):
    v=struct.unpack_from("<I",IMG,a-BASE)[0]
    if LO<=v<HI: hits.append((a,v))
print("指向该区间的 32 位字面量：%d 处"%len(hits))
bypage=collections.Counter(a>>12 for a,_ in hits)
print("字面量所在页分布：")
for p_,n in bypage.most_common(10):
    print("   0x%05X000  %d"%(p_,n))
print("")
for a,v in hits[:20]:
    print("   字面量@0x%08X -> 0x%08X"%(a,v))
