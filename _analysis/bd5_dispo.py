
import sys
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
cands={
 "slot66.obj+0x9758": u32(0x40BBDA68+0x9758),
 "slot68.obj+0x9758": u32(0x40BBDCCC+0x9758),
 "slot67.obj+0x9758": u32(0x40BBDBB8+0x9758),
}
for k,v in cands.items():
    print("%-20s = 0x%08X"%(k,v or 0))
print("")
for k,v in cands.items():
    if not v: continue
    print("=== %s -> 0x%08X ==="%(k,v))
    for off in (0,4,8,0x0c,0x10,0x14,0x18,0x1c,0x20,0x24,0x28,0x44):
        val=u32(v+off)
        extra=""
        if val and 0x40000000<=val<0x42000000:
            vt=u32(val)
            extra="  (-> VT=0x%08X)"%(vt or 0)
        print("   [+0x%02X] = 0x%08X%s"%(off,val or 0,extra))
    print("")
