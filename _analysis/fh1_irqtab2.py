
"""中断处理函数表：索引 = 中断号 + 0x20。读出 IRQ 0..23 的处理函数。"""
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
TAB=0x4030832C
print("异常/中断处理表基址 = 0x%08X"%TAB)
print("")
print("索引 = 中断号 + 0x20 的 IRQ 处理函数：")
for irq in range(0,24):
    a=TAB+(irq+0x20)*4
    v=u32(a) or 0
    tag="  (代码)" if 0x02000000<=v<0x03000000 else ""
    print("   IRQ %2d (索引 0x%02X) @0x%08X = 0x%08X%s"%(irq,irq+0x20,a,v,tag))
print("")
print("异常向量（索引 0..0x1F）：")
for k in range(0,0x20):
    v=u32(TAB+k*4) or 0
    if v: print("   索引 0x%02X = 0x%08X"%(k,v))
