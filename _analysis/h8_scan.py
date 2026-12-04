
import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu

SIG=0x0213F138     # INIT 与 EMTsk 的 +0x78 都是这个值（调度返回地址）
lo,hi=0x40000000,0x40C00000
sig=SIG.to_bytes(4,"little")
hits=[]
a=lo
while a<hi:
    try: chunk=bytes(uc.mem_read(a, 0x10000))
    except Exception: a+=0x10000; continue
    i=chunk.find(sig)
    while i>=0:
        hits.append(a+i); i=chunk.find(sig,i+1)
    a+=0x10000
print("0x%08X 在 DRAM 出现 %d 次" % (SIG, len(hits)))
def u32(x):
    try: return int.from_bytes(bytes(uc.mem_read(x,4)),"little")
    except Exception: return None
def nm(x):
    try: b=bytes(uc.mem_read(x,8))
    except Exception: return None
    return "".join(chr(v) if 32<=v<127 else ("." if v else "") for v in b)
print()
print("%-10s %-10s %-6s %-10s %-14s %s" % ("sigAddr","TCB?","id","+0x0C","+0x24(entry)","name@+0x1C"))
for x in hits[:40]:
    tcb=x-0x78
    nmv=nm(tcb+0x1C)
    two=u32(tcb+0x24)
    e=u32(tcb+0x0C)
    print("%08X  %08X  %-6s %-10s %-14s %r" % (x, tcb,
        u32(tcb+8), "%08X"%e if e is not None else "----",
        "%08X"%two if two is not None else "----", nmv))
