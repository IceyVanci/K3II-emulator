
import sys
sys.path.insert(0,".")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
TARGETS={0x0213EBA4:"set_event(task,bit)", 0x0213E97C:"wait_event(mask,tmo)", 0x0213EA90:"wait_event_by_struct"}
res={k:[] for k in TARGETS}
for i in range(len(IMG)//4):
    w=int.from_bytes(IMG[i*4:i*4+4],"little")
    if (w & 0x0F000000)!=0x0B000000: continue
    a=BASE+i*4
    d=w & 0xFFFFFF
    if d & 0x800000: d-=0x1000000
    t=(a+8+d*4)&0xFFFFFFFF
    if t in res: res[t].append(a)
for t,pts in res.items():
    print("%s 0x%08X 的调用点 %d 个:" % (TARGETS[t], t, len(pts)))
    for p in pts: print("    0x%08X" % p)
    print()
