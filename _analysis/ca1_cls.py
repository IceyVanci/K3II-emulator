
"""找服务类 0x804D 的处理函数（按 §22.2 的分派表 0x02173958 索引）。"""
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
TAB=0x02173958
for cl in (0x804D,0x804F,0x8058,0x8036):
    a=TAB+cl*4
    v=u32(a)
    print("服务类 0x%04X → 表项地址 0x%08X = 0x%08X"%(cl,a,v or 0))
