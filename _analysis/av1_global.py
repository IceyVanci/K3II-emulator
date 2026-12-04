import struct
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
LO,HI=0x40308000,0x40308340
hits={}
for i in range(len(IMG)//4):
    v=int.from_bytes(IMG[i*4:i*4+4],"little")
    if LO<=v<HI:
        hits.setdefault(v,[]).append(BASE+i*4)
print("literals pointing into 0x40308000..0x4030833F: %d distinct" % len(hits))
for v in sorted(hits):
    print("   0x%08X  x%-2d  code at %s" % (v,len(hits[v]),[hex(x) for x in hits[v][:6]]))
