
import re, struct, json
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
out=[]
for a in range(BASE,BASE+N-16,4):
    w0=img32(a)
    if (w0 & 0x0F7F0000)!=0x051F0000: continue
    if ((w0>>12)&0xF)!=0: continue
    if img32(a+4)!=0xE92D4010: continue
    if img32(a+8)!=0xE5900000: continue
    if img32(a+12)!=0xE3100001: continue
    # walk forward collecting ldr r0,[pc,#imm] until return
    obj=None
    for k in range(0,0x80,4):
        w=img32(a+k)
        if w is None: break
        if (w & 0x0FFFF000)==0x0E92D0000: break   # another push -> different function
        if w in (0xE12FFF1E,): break               # bx lr
        if (w & 0x0F7F0000)==0x051F0000 and ((w>>12)&0xF)==0:
            d=w & 0xFFF
            lit=a+k+8+d
            v=img32(lit)
            if v is not None and 0x40000000<=v<0x42000000: obj=v
    if obj: out.append({"getter":"0x%08X"%a,"obj":"0x%08X"%obj})
json.dump(out,open("_analysis/singletons.json","w"),indent=0)
print("singletons saved: %d"%len(out))
import collections
buck=collections.Counter(int(e["getter"],16)>>16 for e in out)
print("by 64K region:",{("0x%05X"%k):v for k,v in sorted(buck.items())})
