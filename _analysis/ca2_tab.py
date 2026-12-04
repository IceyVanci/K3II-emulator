
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def find(v):
    nd=struct.pack("<I",v); out=[]; i=0
    while True:
        j=IMG.find(nd,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    return out
for v,name in [(0x0212AB44,"服务类 0x8036 处理函数"),(0x0213EE24,"服务类 0x8058 处理函数"),
               (0x0212A950,"服务类 0x8035 处理函数")]:
    s=find(v)
    print("%s 0x%08X 作为字面量出现 %d 处: %s"%(name,v,len(s),", ".join("0x%08X"%x for x in s[:8])))
print("")
print("如果这些地址相邻存放，就能推出表的基址与索引步长：")
s1=find(0x0212AB44); s2=find(0x0213EE24)
if s1 and s2:
    print("   0x8036 → 存放于 0x%08X"%s1[0])
    print("   0x8058 → 存放于 0x%08X"%s2[0])
    print("   差值 = %d 字节；类别差 = 0x%X → 步长 = %.1f"%(s2[0]-s1[0],0x8058-0x8036,(s2[0]-s1[0])/(0x8058-0x8036)))
