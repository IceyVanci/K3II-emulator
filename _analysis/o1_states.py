
import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
BASE=0x409F8008; STRIDE=0xF0
def u8(a): return uc.mem_read(a,1)[0]
def u32(a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
def nm(a):
    b=bytes(uc.mem_read(a,8))
    return "".join(chr(x) for x in b if 32<=x<127)
from collections import Counter
st=Counter()
print("%-4s %-10s %-6s %-8s %-10s %-8s %s" % ("n","addr","状态","ID","+0x24入口","链?","名字"))
for n in range(120):
    a=BASE+n*STRIDE
    try:
        s=u8(a+0x3B)
    except Exception:
        break
    st[s]+=1
    if n<20 or s!=2:
        nx=u32(a); nxt=u32(a+4)
        print("%-4d 0x%08X 0x%-4X %-8d 0x%08X %-8s %r" % (
            n,a,s,u32(a+8),u32(a+0x24),
            "自指" if nx==a and nxt==a else "在链",
            nm(a+0x1C)))
print()
print("状态字节分布:", dict(st))
