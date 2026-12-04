
"""确定 IRQ 注册表里"处理函数指针"到底在项内的哪个偏移。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
BASE_T=0x409F2808
off=collections.Counter()
for irq in range(64):
    for k in range(16):
        v=u32(BASE_T+irq*0x40+k*4) or 0
        if 0x02000000<=v<0x03000000: off[k*4]+=1
print("项内各偏移出现代码地址的次数：")
for o,n in sorted(off.items()):
    print("   +0x%02X : %d"%(o,n))
print("")
# 用出现最多的偏移列出 IRQ
best=max(off,key=lambda o: off[o]) if off else None
print("最可能的处理函数偏移 = +0x%02X"%best if best is not None else "无")
if best is not None:
    print("对应 IRQ 列表：")
    for irq in range(64):
        v=u32(BASE_T+irq*0x40+best) or 0
        if 0x02000000<=v<0x03000000:
            print("   IRQ %2d -> 0x%08X"%(irq,v))
