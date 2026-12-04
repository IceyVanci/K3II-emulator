
"""dump 0x02A730E0-0x02A73240 的 vtable/数据区。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
print("=== 0x02A730E0 - 0x02A73240 ===")
for a in range(0x02A730E0,0x02A73240,4):
    v=u32(a)
    tag=""
    if 0x02000000<=v<0x03000000: tag="  (代码/数据)"
    if v==0: tag="  (空)"
    mark=""
    if a in (0x02A730FC,0x02A73110,0x02A7313C): mark="  <<< 已知槽"
    print("  0x%08X: 0x%08X%s%s"%(a,v,tag,mark))
print("")
print("=== vtable 起点候选：向上找连续指针区的开始 ===")
a=0x02A73000
prev=None
for x in range(0x02A73000,0x02A73200,4):
    v=u32(x)
    if v==0: continue
    print("  0x%08X: 0x%08X"%(x,v))
