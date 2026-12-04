import sys, struct
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
out=[]
for i in range(len(IMG)//4):
    w=int.from_bytes(IMG[i*4:i*4+4],"little")
    if (w & 0xFFFFF000)!=0xE5C00000: continue
    if (w & 0xFFF)!=0x44: continue
    a=BASE+i*4
    out.append((a,w))
print("strb rX,[rY,#0x44] sites in image: %d" % len(out))
for a,w in out:
    rn=(w>>16)&0xF; rd=(w>>12)&0xF
    print("   0x%08X  strb r%d,[r%d,#0x44]" % (a,rd,rn))
