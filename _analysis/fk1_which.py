
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
TBL=0x409F2808
print("注册表 0x%08X，每项 0x40 字节" % TBL)
for irq in range(0,64):
    a=TBL+irq*0x40
    h=u32(a+0x0C) or 0
    if h:
        print("   IRQ %d 有处理函数 0x%08X"%(irq,h))
        print("      项内容:", " ".join("%08X"%(u32(a+k*4) or 0) for k in range(16)))
