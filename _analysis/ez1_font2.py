
"""0x029E399C 是另一份字形数据（可能是 1bpp 点阵）。找它的引用与表。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0]
def find(v):
    nd=struct.pack("<I",v); out=[]; i=0
    while True:
        j=IMG.find(nd,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    return out
for v in (0x029E399C,0x029E1170,0x029E1314):
    s=find(v)
    print("0x%08X 被字面量引用 %d 处: %s"%(v,len(s),", ".join("0x%08X"%x for x in s[:6])))
print("")
print("=== 0x029E3900..0x029E39A0 附近（找表）===")
for a in range(0x029E3900,0x029E39A0,4):
    v=u32(a)
    tag=""
    if 0x02000000<=v<0x03000000: tag="  (镜像内地址)"
    print("   0x%08X = 0x%08X%s"%(a,v,tag))
