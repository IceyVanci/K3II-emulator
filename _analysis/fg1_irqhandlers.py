
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=len(IMG)-4 else 0
print("=== 字面量 ===")
for a in (0x022EC314,0x022EC30C,0x022EC310,0x022EC318,0x022EC2BC+0x18):
    print("   0x%08X = 0x%08X"%(a,img32(a)))
print("")
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
lit=img32(0x022EC314)
print("0x022EC314 = 0x%08X"%(lit))
if 0x40000000<=lit<0x41000000:
    base=u32(lit)
    print("  [0x%08X] = 0x%08X  （中断处理函数表基址）"%(lit,base or 0))
    if base:
        print("  表内容（索引 = 中断号+0x20）：")
        for k in range(0,24):
            v=u32(base+k*4) or 0
            tag="  (代码)" if 0x02000000<=v<0x03000000 else ""
            print("     [%2d] 0x%08X%s"%(k,v,tag))
