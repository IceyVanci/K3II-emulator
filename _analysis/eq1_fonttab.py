
"""字库定位：0x0282AC64 的 ldr r6,[pc,#0xb4] → 字库表基址。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=len(IMG)-4 else 0
lit=0x0282AC68+0xb4
print("字面量地址 0x%08X = 0x%08X"%(lit,u32(lit)))
tbl=u32(lit)
print("")
print("字库表基址 = 0x%08X"%tbl)
print("（代码里还有 add r7, r6, #0x1a4 → 0x%08X，说明表后面还有别的结构）"%(tbl+0x1a4))
print("")
print("字形指针表（0x20..0x86 共 103 项，每项 4 字节）：")
for k in range(0,24):
    a=tbl+k*4
    v=u32(a)
    print("   字符 '%s'(0x%02X) -> 0x%08X"%(chr(0x20+k),0x20+k,v))
