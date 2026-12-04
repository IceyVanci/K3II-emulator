
import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
EM=0x409F80F8
target=EM.to_bytes(4,"little")
lo,hi=0x40000000,0x42000000
hits=[]
a=lo
while a<hi:
    try: chunk=bytes(uc.mem_read(a,0x10000))
    except Exception:
        a+=0x10000; continue
    i=chunk.find(target)
    while i>=0:
        hits.append(a+i); i=chunk.find(target,i+1)
    a+=0x10000
print("DRAM 中指向 EMTsk 控制块 0x%08X 的字共 %d 处：" % (EM,len(hits)))
for h in hits[:30]:
    ctx=""
    try:
        w=[int.from_bytes(bytes(uc.mem_read(h-8+4*k,4)),"little") for k in range(5)]
        ctx="上下文: " + " ".join("0x%08X"%x for x in w)
    except Exception: pass
    print("   0x%08X  %s" % (h, ctx))
print()
# 顺便看对象 3 表项 +0x00 指向的 0x40A019A8 是什么
def u32(x): return int.from_bytes(bytes(uc.mem_read(x,4)),"little")
print("对象3 表项链: 0x%08X -> 0x%08X / 0x%08X" % (0x409F81E8, u32(0x409F81E8), u32(0x409F81EC)))
print("0x40A019A8 处: 0x%08X 0x%08X 0x%08X 0x%08X" % (
    u32(0x40A019A8), u32(0x40A019AC), u32(0x40A019B0), u32(0x40A019B4)))
