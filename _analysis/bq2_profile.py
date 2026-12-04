
"""解码镜像的分段画像：找全零块/低熵块——有没有"解不出来"的资源区。"""
import math, collections
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def prof(b):
    c=collections.Counter(b); n=len(b)
    h=-sum((v/n)*math.log2(v/n) for v in c.values()) if n else 0
    return h, c.get(0,0)/n
print("%-10s %-6s %-6s %-8s"%("地址","熵","零占比","判定"))
runs=[]
for a in range(BASE,BASE+len(IMG),0x10000):
    o=a-BASE
    b=IMG[o:o+0x10000]
    if len(b)<0x1000: continue
    h,z=prof(b)
    tag=""
    if z>0.95: tag="全零"
    elif h<1.0: tag="极低熵"
    elif h>7.5: tag="高熵(可能压缩)"
    if tag: runs.append((a,tag,h,z))
print("异常块：%d 个（共 %d 块）"%(len(runs),len(IMG)//0x10000))
# 合并连续
if runs:
    cur=[runs[0]]
    for r in runs[1:]:
        if r[0]==cur[-1][0]+0x10000 and r[1]==cur[-1][1]: cur.append(r)
        else:
            a0,a1=cur[0][0],cur[-1][0]+0x10000
            print("   0x%08X-0x%08X  %-14s  %d KB"%(a0,a1,cur[0][1],(a1-a0)//1024))
            cur=[r]
    a0,a1=cur[0][0],cur[-1][0]+0x10000
    print("   0x%08X-0x%08X  %-14s  %d KB"%(a0,a1,cur[0][1],(a1-a0)//1024))
print("")
nb=len(IMG)//0x10000
tot=sum(prof(IMG[i*0x10000:(i+1)*0x10000])[0] for i in range(nb))
print("平均熵 %.2f"%(tot/nb))
