
"""比较原始包 fwdc230b.bin 与解码镜像 p0_image.bin：它们是什么关系？"""
import os
raw=open(r"_research\k3ii_fw\fwdc230b.bin","rb").read()
img=open(r"_analysis/p0_image.bin","rb").read()
print("raw 大小 = %d (0x%X)"%(len(raw),len(raw)))
print("img 大小 = %d (0x%X)   差 = %d"%(len(img),len(img),len(img)-len(raw)))
print("")
print("raw 前 64 字节:", raw[:64].hex())
print("img 前 64 字节:", img[:64].hex())
print("")
# 取解码镜像里几段签名，看它们在 raw 里的位置
def find_in_raw(off,n=32):
    seg=img[off:off+n]
    i=raw.find(seg)
    return i
for off,label in [(0x000, "复位入口"),(0x200,"代码 0x02000200"),(0x0ED0000,"数据区 0x02ED0000"),
                  (0x0F00000,"末尾 0x02F00000")]:
    if off+32>len(img): continue
    i=find_in_raw(off)
    print("%-22s img@0x%08X 在 raw 中: %s"%(label,0x02000000+off,"0x%08X"%i if i>=0 else "未找到"))
print("")
# raw 里有没有那块 960KB 零区对应内容？取 img 零区前后各 32 字节
z0,z1=0x021C0000,0x022C0000
print("零区 0x%08X-0x%08X 升级后总长 %d KB，全零"% (z0,z1,(z1-z0)//1024))
for probe in (z0,z1):
    s=img[probe-0x02000000:probe-0x02000000+32]
    print("   边界 0x%08X 处 img 字节: %s"%(probe,s.hex()[:48]))
