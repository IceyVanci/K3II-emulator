import sys
sys.path.insert(0,".")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
out=[]
for i in range(len(IMG)//4):
    w=int.from_bytes(IMG[i*4:i*4+4],"little")
    if (w & 0x0FF0F000)!=0x05C00000: continue
    if (w & 0xFFF)!=0x44: continue
    a=BASE+i*4
    out.append((a,w))
print("strb rX,[rY,#0x44] (any condition) sites: %d" % len(out))
for a,w in out[:60]:
    rd=(w>>12)&0xF; rn=(w>>16)&0xF; cond=w>>28
    print("   0x%08X  cond=0x%X strb r%d,[r%d,#0x44]" % (a,cond,rd,rn))
