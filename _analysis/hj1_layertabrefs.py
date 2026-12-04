
"""找所有引用层描述表 0x404A7900 及其相邻项的字面量，定位图层登记代码。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def find(v):
    nd=struct.pack("<I",v); out=[]; i=0
    while True:
        j=IMG.find(nd,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    return out
for v in (0x404A7900,0x404A7920,0x404A7940,0x404A7960,0x404A7980):
    s=find(v)
    print("0x%08X 作为字面量出现 %d 处: %s"%(v,len(s),", ".join("0x%08X"%x for x in s[:8])))
print("")
# 也找 0x404A79xx 附近的绝对地址字面量
print("0x404A79xx / 0x404A7Axx 区间的字面量：")
seen={}
for a in range(BASE,BASE+N-4,4):
    w=struct.unpack_from("<I",IMG,a-BASE)[0]
    if 0x404A7900<=w<0x404A7B00:
        seen.setdefault(w,[]).append(a)
for v in sorted(seen):
    print("   0x%08X 出现 %d 处: %s"%(v,len(seen[v]),", ".join("0x%08X"%x for x in seen[v][:6])))
