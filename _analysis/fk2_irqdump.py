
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
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
TBL=0x409F2808
for irq in (0,1,2,29,30,61):
    a=TBL+irq*0x40
    print("IRQ %d @0x%08X:"%(irq,a))
    print("   ", " ".join("%08X"%(u32(a+k*4) or 0) for k in range(16)))
print("")
# 统计 +0x0C 处像代码地址的项
n=0
for irq in range(64):
    v=u32(TBL+irq*0x40+0x0C) or 0
    if 0x02000000<=v<0x03000000: n+=1
print("64 个槽中 +0x0C 落在代码段的：%d 个"%n)
# 也统计 +0x04
n2=0
for irq in range(64):
    v=u32(TBL+irq*0x40+0x04) or 0
    if 0x02000000<=v<0x03000000: n2+=1
print("64 个槽中 +0x04 落在代码段的：%d 个"%n2)
