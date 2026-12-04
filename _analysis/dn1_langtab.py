
"""谁引用语种表 0x02E4B000？"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def refs(v):
    nd=struct.pack("<I",v); out=[]; i=0
    while True:
        j=IMG.find(nd,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    return out
for v in (0x02E4B000, 0x02E4B004, 0x02DD0000):
    s=refs(v)
    print("0x%08X 被引用 %d 处: %s"%(v,len(s),", ".join("0x%08X"%x for x in s[:6])))
print("")
# 语种表里的第一个指针
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0]
print("0x02E4B000 起的 20 个指针：")
for k in range(20):
    v=u32(0x02E4B000+4*k)
    print("   [%2d] 0x%08X"%(k,v))
