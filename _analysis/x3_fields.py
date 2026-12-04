
import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
BASE=0x409F8008; STRIDE=0xF0
def u32(a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
print("%-4s %-10s %-6s %-10s %-10s %-10s %s" % ("槽","TCB","状态","+0x50","+0x50目标","+0x80","掩码"))
for n in (1,2,3,4,20):
    a=BASE+n*STRIDE
    p50=u32(a+0x50); w80=u32(a+0x80)
    tgt = u32(p50) if 0x40000000<=p50<0x42000000 else None
    desc=u32(a+0x40)
    mask = u32(desc) if 0x02000000<=desc<0x03100000 else None
    print("%-4d 0x%08X 0x%-4X 0x%08X 0x%-10s 0x%08X %s" % (
        n,a,uc.mem_read(a+0x3B,1)[0],p50,
        ("0x%08X"%tgt) if tgt is not None else "-", w80,
        ("0x%X"%mask) if mask is not None else "-"))
