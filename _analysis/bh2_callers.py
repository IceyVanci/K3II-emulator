import sys
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def callers(target):
    out=[]
    for i in range(len(IMG)//4):
        w=int.from_bytes(IMG[i*4:i*4+4],"little")
        if (w & 0x0F000000)!=0x0B000000: continue
        a=BASE+i*4; d=w & 0xFFFFFF
        if d & 0x800000: d-=0x1000000
        if ((a+8+d*4)&0xFFFFFFFF)==target: out.append(a)
    return out
for t,name in ((0x02714F54,"start-work"),(0x02714DB0,"dispatch"),(0x02714D8C,"helper")):
    print("%s 0x%08X callers: %s" % (name,t,[hex(x) for x in callers(t)[:10]]))
