
import sys
sys.path.insert(0,".")
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a):
    o=a-BASE
    return int.from_bytes(img[o:o+4],"little") if 0<=o<=len(img)-4 else None
for a in (0x02153580,0x021535A0,0x02153578,0x02153588):
    print("0x%08X: 0x%08X" % (a, u32(a)))
print()
print("0x02153560..0x021535D0 的内容:")
for a in range(0x02153560,0x021535D0,4):
    v=u32(a)
    print("   0x%08X: 0x%08X" % (a,v))
