
"""找 "(Icon Decoder)" 名字指针所在的描述结构，与 Font 结构对比。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=len(IMG)-4 else 0
def txt(a,n=26):
    o=a-BASE
    return "".join(chr(c) if 32<=c<127 else "." for c in IMG[o:o+n]) if 0<=o<len(IMG) else ""
def find(v):
    nd=struct.pack("<I",v); out=[]; i=0
    while True:
        j=IMG.find(nd,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    return out
for v,name in [(0x02A4E37C,"(Icon Decoder)"),(0x02A4E38E,"(Font Decoder)")]:
    s=find(v)
    print("%s 名字指针出现在：%s"%(name, ", ".join("0x%08X"%x for x in s)))
    for a in s[:2]:
        print("   === 0x%08X 前后 12 字 ==="%a)
        for k in range(-4,8):
            ad=a+4*k
            val=u32(ad)
            tag=""
            if 0x02000000<=val<0x03000000: tag="  -> "+txt(val,24)
            print("      0x%08X = 0x%08X%s"%(ad,val,tag))
        print("")
