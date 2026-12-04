
import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
BASE=0x409F8008; STRIDE=0xF0
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
print("%-4s %-10s %-6s %-12s %-12s %-10s %s" % ("槽","TCB","状态","+0x40","等待请求","掩码<<16","等待的事件位"))
for n in range(29):
    a=BASE+n*STRIDE
    st=uc.mem_read(a+0x3B,1)[0]
    wq=u32(a+0x40)
    mask="-"; raw="-"
    if wq and 0x40000000<=wq<0x42000000:
        raw=u32(wq)
        if raw is not None:
            m=raw>>16
            bits=",".join(str(i+1) for i in range(8) if (m>>i)&1)
            mask=bits or "(无)"
    print("%-4d 0x%08X 0x%-4X 0x%08X   0x%08X   %-10s %s" % (
        n, a, st, wq or 0, (raw if isinstance(raw,int) else 0), ("0x%04X"%(raw>>16)) if isinstance(raw,int) else "-", mask))
