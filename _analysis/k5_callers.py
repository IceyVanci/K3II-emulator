
import sys, struct
sys.path.insert(0,".")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def w(a):
    o=a-BASE
    return struct.unpack("<I", IMG[o:o+4])[0] if 0<=o<=len(IMG)-4 else None
def find_start(x, limit=0x200):
    a=x
    for _ in range(limit):
        v=w(a)
        if v is None: return None
        if (v & 0xFFFF0000)==0xE92D0000 and (v & 0x4000):   # push with lr
            return a
        a-=4
    return None
for probe in (0x02136B9C, 0x021364A4, 0x0213653C):
    s=find_start(probe)
    print("0x%08X 所在函数的入口大约是 0x%08X (word=0x%08X)" % (probe, s, w(s)))
print()
# 找谁调用了这些入口
def callers(target, limit=10):
    out=[]; t=BASE
    for i in range(len(IMG)//4):
        instr=int.from_bytes(IMG[i*4:i*4+4],"little")
        if (instr & 0x0F000000)!=0x0B000000: continue
        a=BASE+i*4
        d=instr & 0xFFFFFF
        if d & 0x800000: d-=0x1000000
        if ((a+8+d*4)&0xFFFFFFFF)==target:
            out.append(a)
            if len(out)>=limit: break
    return out
for probe in (0x02136B9C, 0x021364A4, 0x0213653C):
    s=find_start(probe)
    if s: print("0x%08X 的直接调用者: %s" % (s, [hex(x) for x in callers(s)]))
