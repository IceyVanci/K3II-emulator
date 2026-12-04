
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
def nm(a):
    try: b=bytes(uc.mem_read(a,8))
    except Exception: return None
    return "".join(chr(x) if 32<=x<127 else ("." if x else "") for x in b)
named=[]
for n in range(120):
    a=BASE+n*STRIDE
    nmv=nm(a+0x1C)
    if nmv is None:
        print("n=%d @%08X 未映射 —— 表长度到此为止" % (n,a)); break
    if nmv and nmv[0].isalpha():
        named.append((n,a,nmv,u32(a+8),u32(a+0x0C)))
        print("n=%-3d @%08X id=%-3d +0x0C=%08X  name=%r" % (
            n,a,u32(a+8) or -1,u32(a+0x0C) or 0,nmv))
print()
print("带名字的条目:", len(named))
print("表项总跨度: 0x%X .. 0x%X" % (BASE, BASE+119*STRIDE))
