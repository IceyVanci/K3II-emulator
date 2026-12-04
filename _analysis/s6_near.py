
import sys
sys.path.insert(0,".")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
hits={}
for i in range(len(IMG)//4):
    v=int.from_bytes(IMG[i*4:i*4+4],"little")
    if 0x40308000<=v<0x40308100:
        hits.setdefault(v,[]).append(BASE+i*4)
print("镜像里指向 0x40308000..0x403080FF 的字面量：")
for v in sorted(hits):
    print("   0x%08X  出现 %d 次: %s" % (v, len(hits[v]), [hex(x) for x in hits[v][:6]]))
