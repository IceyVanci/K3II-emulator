
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
for a in range(0x02000040,0x020000A0,4):
    print("   0x%08X = 0x%08X"%(a,u32(a) or 0))
print("")
print("=== 0x020000C0..0x02000140（可能是中断号→处理函数表）===")
for a in range(0x020000C0,0x02000140,4):
    v=u32(a) or 0
    tag=""
    if 0x02000000<=v<0x03000000: tag="  (代码地址)"
    print("   0x%08X = 0x%08X%s"%(a,v,tag))
