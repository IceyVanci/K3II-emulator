
"""0x804D 处理函数里各个错误字面量的值。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x0212E91C..0x0212ED20 里的 PC 相对字面量 ===")
for a in range(0x0212E91C,0x0212ED20,4):
    w=struct.unpack_from("<I",IMG,a-BASE)[0]
    if (w & 0x0F7F0000)!=0x051F0000: continue
    if ((w>>12)&0xF)==0xF: continue
    dirn=(w>>23)&1
    off=(w & 0xFFF)
    lit = a+8+off if dirn else a+8-off
    if not (BASE<=lit<BASE+len(IMG)-4): continue
    v=struct.unpack_from("<I",IMG,lit-BASE)[0]
    tag=""
    if 0xFF000000<=v<=0xFFFFFFFF: tag="  <-- 错误码"
    elif 0x02000000<=v<0x03000000: tag="  (代码/数据地址)"
    print("   0x%08X 字面量@0x%08X = 0x%08X%s"%(a,lit,v,tag))
