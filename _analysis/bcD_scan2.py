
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
    try: b=bytes(uc.mem_read(a,step))
    except Exception:
        a+=step; continue
    for k in range(0,len(b)-4,4):
        v=struct.unpack_from("<I",b,k)[0]
        if VT_LO<=(v&~1)<VT_HI: cands.append((a+k,v))
    a+=step
def rd(a,n=4):
    try: return int.from_bytes(bytes(uc.mem_read(a,n)),"little")
    except Exception: return None
seen=set()
print("candidates whose vtable has >=2 entries in LVS module 0x02660000-0x02680000:")
out=[]
for obj,vt in cands:
    if obj in seen: continue
    seen.add(obj)
    n=0; ents=[]
    for k in range(0,32):
        e=rd((vt&~1)+k*4)
        if e is None: break
        ents.append(e)
        if 0x02660000<=(e&~1)<0x02680000: n+=1
    if n>=2:
        p=rd(obj+0xAC8C); bb=rd(obj+0xACAD,1); q=rd(obj+0x9758)
        out.append((obj,vt,n,ents,p,bb,q))
print("count=%d"%len(out))
for obj,vt,n,ents,p,bb,q in out[:15]:
    print(" obj=0x%08X vt=0x%08X lvs_entries=%d [AC8C]=0x%08X byte[ACAD]=%s [9758]=0x%08X"%(obj,vt,n,p or 0,bb,q or 0))
    print("      vt: "+" ".join("0x%08X"%e for e in ents[:8]))
