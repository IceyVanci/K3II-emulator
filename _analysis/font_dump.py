
"""font_dump.py —— 把固件字库的 103 个字形原样导出（供后续像素级还原用）。

位置（由 0x0282AC54 的查表逻辑确定）：
  字形偏移表 0x029E1170（103 × 4 字节）
  字形数据   0x029E1314（= 表 + 0x1a4）
"""
import sys, struct, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
TBL=0x029E1170; DATA=0x029E1314
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0]
out={}
for i in range(103):
    ch=chr(0x20+i)
    o=u32(TBL+i*4); o2=u32(TBL+(i+1)*4)
    d=IMG[DATA-BASE+o:DATA-BASE+o2]
    out[ch]={"offset":o,"len":len(d),"hex":d.hex()}
json.dump(out,open("_analysis/font_dump.json","w",encoding="utf-8"),ensure_ascii=False,indent=0)
print("已写 _analysis/font_dump.json：103 个字形")
tot=sum(v["len"] for v in out.values())
print("字形数据总计 %d 字节，最短 %d，最长 %d"%(tot,
    min(v["len"] for v in out.values()),max(v["len"] for v in out.values())))
print("")
print("各字形长度分布：")
import collections
buckets=collections.Counter()
for ch,v in out.items(): buckets[v["len"]//16]+=1
for k in sorted(buckets): print("   %3d-%3d 字节: %d 个"%(k*16,k*16+15,buckets[k]))
print("")
print("前 6 个字形完整十六进制：")
for ch in " !\"#":
    print("   '%s' (%d): %s"%(ch,out[ch]["len"],out[ch]["hex"]))
