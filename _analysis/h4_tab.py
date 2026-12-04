
import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
BASE=0x409F8008
STRIDE=0xF0
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def name(a):
    try:
        b=bytes(uc.mem_read(a,8))
    except Exception: return None
    s="".join(chr(x) if 32<=x<127 else ("." if x else "") for x in b)
    return s
print("%-3s %-10s %-9s %-9s %-9s %-9s %-9s %s" % ("n","addr","prev","next","+0x08","+0x0C","+0x48","name@+0x1C"))
found=[]
for n in range(20):
    a=BASE+n*STRIDE
    nm=name(a+0x1C)
    if nm is None: break
    if not nm or not all(32<=ord(ch)<127 or ch=="." for ch in nm):
        pass
    row=[u32(a+k) for k in (0x00,0x04,0x08,0x0C,0x48)]
    print("%-3d %08X %-9s %-9s %-9s %-9s %-9s %r" % (
        n, a,
        "%08X"%row[0] if row[0] else "-", "%08X"%row[1] if row[1] else "-",
        "%08X"%row[2] if row[2] else "-", "%08X"%row[3] if row[3] else "-",
        "%08X"%row[4] if row[4] else "-", nm))
    found.append((n,a,nm))
print()
print("看起来像任务的条目数:", len([f for f in found if f[2] and f[2][0].isalpha()]))
