
"""修正 PC 计算：ldr r6,[pc,#0xb4] @0x0282AC64 → 字面量在 0x0282AD20。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=len(IMG)-4 else 0
for lit in (0x0282AD20,0x0282AD1C,0x0282AD24):
    v=u32(lit)
    print("字面量 0x%08X = 0x%08X"%(lit,v))
print("")
tbl=u32(0x0282AD20)
print("候选字库表基址 = 0x%08X"%tbl)
print("字形指针（char 0x20 起）：")
for k in range(0,16):
    a=tbl+k*4
    v=u32(a)
    note=""
    if 0x02000000<=v<0x03000000: note="  -> 指向镜像内"
    print("   '%s' -> 0x%08X%s"%(chr(0x20+k),v,note))
