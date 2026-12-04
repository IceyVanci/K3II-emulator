import sys
sys.path.insert(0,".")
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
targets=[0x02665850,0x0266C428]
for t in targets:
    print("callers of 0x%08X: %s" % (t,[hex(x) for x in callers(t)[:10]]))
