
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
TB=0x409F8008; STR=0xF0
for n in (66,67,68,74):
    a=TB+n*STR
    obj=u32(a+0x0C); ent=u32(a+0x24); st=u8(a+0x3B)
    vt=u32(obj) if obj else None
    main=u32(vt+8) if vt else None
    print("slot %2d st=%d entry=0x%08X obj=0x%08X vt=0x%08X main=0x%08X"%(n,st or 0,ent or 0,obj or 0,vt or 0,main or 0))
    if obj:
        print("        [obj+0xAC8C]=0x%08X byte[obj+0xACAD]=%s [obj+0x9758]=0x%08X byte[obj+0xD258]=%s"%(
            u32(obj+0xAC8C) or 0,u8(obj+0xACAD),u32(obj+0x9758) or 0,u8(obj+0xD258)))
print("")
print("first 24 words of slot68 obj:")
o=u32(TB+68*STR+0x0C)
print("   "+" ".join("0x%08X"%(u32(o+k*4) or 0) for k in range(24)))
