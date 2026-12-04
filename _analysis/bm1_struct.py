
import sys
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
lit=0x024F3BAC
p=u32(lit)
print("字面量 0x%08X(镜像内) = 0x%08X"%(lit, IMG[lit-0x02000000:lit-0x02000000+4] and int.from_bytes(IMG[lit-0x02000000:lit-0x02000000+4],"little")))
print("运行时 *(0x%08X) = 0x%08X"%(lit,p or 0))
if p:
    print("")
    print("=== 结构体 0x%08X 前 0x30 字 ==="%(p))
    for k in range(0x30):
        v=u32(p+k*4)
        print("   [+0x%02X] = 0x%08X"%(k*4,v if v is not None else 0))
