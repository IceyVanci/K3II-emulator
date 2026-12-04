
"""中断处理注册表：基址 [0x02152228]，每项 0x40 字节，+0xC 是处理函数。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=len(IMG)-4 else 0
lit=0x02151BFC+0x618
print("ldr ip,[pc,#0x618] @0x02151BF4 → 字面量@0x%08X = 0x%08X"%(lit,img32(lit)))
lit2=0x02151C08+0x620
print("ldr ip,[pc,#0x620] @0x02151C00 → 字面量@0x%08X = 0x%08X"%(lit2,img32(lit2)))
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u16(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,2)),"little")
    except Exception: return None
base_ptr=img32(lit2)
tbl=u32(base_ptr) or 0
print("")
print("注册表基址 = [0x%08X] = 0x%08X"%(base_ptr,tbl))
if tbl:
    print("每项 0x40 字节；读 IRQ 0..31 的处理函数：")
    for irq in range(0,32):
        a=tbl+irq*0x40
        h=u32(a+0x0C) or 0
        if h:
            print("   IRQ %2d  handler=0x%08X  +0x1C=%d"%(irq,h,u16(a+0x1C) or 0))
    print("")
    n=sum(1 for irq in range(0,64) if (u32(tbl+irq*0x40+0x0C) or 0))
    print("全部 64 个槽里有处理函数的：%d 个"%n)
