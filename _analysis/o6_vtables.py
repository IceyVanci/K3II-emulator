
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
rows=[]
for n in range(2,29):
    a=BASE+n*STRIDE
    cands=[]
    for off in range(0,0xF0,4):
        v=u32(a+off)
        if v is None: continue
        if 0x40000000<=v<0x42000000:
            w0=u32(v)
            if w0 is not None and (0x02000000<=w0<0x03000000 or 0x02A00000<=w0<0x02B00000):
                cands.append((off,v,w0))
    rows.append((n,a,cands))
print("%-4s %-10s %s" % ("n","slot","候选(+偏移 -> 目标 -> 目标首字)"))
for n,a,cands in rows:
    txt = "; ".join("+0x%02X->0x%08X w0=0x%08X" % c for c in cands[:4])
    print("%-4d 0x%08X %s" % (n,a,txt or "(无)"))
