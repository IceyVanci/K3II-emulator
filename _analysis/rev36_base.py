
"""决定性检查：向量表与复位代码里的字面量，判断真实基址是 0x01000000 还是 0x02000000。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
def u32(off): return int.from_bytes(IMG[off:off+4],"little")
print("=== 向量表（file 0x00-0x20）===")
for i in range(0,0x20,4):
    print("   file+0x%02X = 0x%08X"%(i,u32(i)))
print("")
print("=== 向量表目标字（file 0x20-0x40）===")
for i in range(0x20,0x40,4):
    v=u32(i)
    tag=""
    if v>=0x01000000 and v<0x03000000: tag="  <- 代码地址"
    print("   file+0x%02X = 0x%08X%s"%(i,v,tag))
print("")
print("=== 复位代码(file 0x200)里的字面量 ===")
# ldr r0,[pc,#0x248] @ file 0x200 -> pc=0x208 +0x248 = 0x450
for pc,want in ((0x200,0x248),(0x204,0x248),(0x210,0x240),(0x218,0x238)):
    tgt=pc+8+want
    print("   file+0x%03X 的字面量 -> file+0x%03X = 0x%08X"%(pc,tgt,u32(tgt)))
print("")
print("=== file 0x800 附近（常见初始化数据）===")
for i in range(0x800,0x820,4):
    print("   file+0x%03X = 0x%08X"%(i,u32(i)))
