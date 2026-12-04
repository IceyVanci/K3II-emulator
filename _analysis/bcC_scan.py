
import sys, struct
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
LO,HI=0x40400000,0x40C40000
VT_LO,VT_HI=0x029E0000,0x02B00000
cands=[]
step=0x10000
a=LO
while a<HI:
    try:
        b=bytes(uc.mem_read(a,step))
    except Exception:
        a+=step; continue
    for k in range(0,len(b)-4,4):
        v=struct.unpack_from("<I",b,k)[0]
        if VT_LO<= (v & ~1) < VT_HI:
            cands.append((a+k,v))
    a+=step
print("RAM words pointing into vtable band: %d"%len(cands))
def rd(a,n=4):
    try: return int.from_bytes(bytes(uc.mem_read(a,n)),"little")
    except Exception: return None
# widen: candidate objects must have plausible [+0xAC8C] pointer and byte[+0xACAD]<=1
good=[]
for obj,vt in cands:
    p=rd(obj+0xAC8C)
    if p is None: continue
    bb=rd(obj+0xACAD,1)
    if bb is None: continue
    if bb>1: continue
    # vtable should contain at least one pointer into LVS module 0x02660000-0x02680000
    ins_lvs=False
    for k in range(0,40):
        e=rd((vt&~1)+k*4)
        if e is None: break
        if 0x02660000<=(e&~1)<0x02680000: ins_lvs=True; break
    good.append((obj,vt,p,bb,ins_lvs))
print("candidates passing shape test: %d"%len(good))
for obj,vt,p,bb,ins_lvs in good[:20]:
    print("   obj=0x%08X vt=0x%08X [+0xAC8C]=0x%08X byte[+0xACAD]=%d lvs_vt=%s"%(obj,vt,p,bb,ins_lvs))
