
import struct
img = open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
N=len(img)//4
words=struct.unpack_from("<%dI"%N, img, 0)
def callers(t):
    out=[]
    for i,w in enumerate(words):
        if (w>>25)&7==5 and (w>>28)!=0xF:
            imm=w&0xFFFFFF
            if imm&0x800000: imm-=0x1000000
            if ((BASE+i*4+8+imm*4)&0xFFFFFFFF)==t:
                out.append(BASE+i*4)
    return out
for t in (0x02712828, 0x02712860, 0x02712844):
    lst=callers(t)
    print("%08X callers (%d): %s" % (t,len(lst), " ".join("%08X"%a for a in lst[:30])))
