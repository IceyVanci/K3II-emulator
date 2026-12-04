import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
TB=0x409F8008; STR=0xF0
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def slot_of(tcb):
    if tcb is None or not (TB<=tcb<TB+120*STR): return None
    d=tcb-TB
    return d//STR if d%STR==0 else None
def name_of(tcb):
    try:
        b=bytes(uc.mem_read(tcb+0x1C,8))
        return "".join(chr(x) for x in b if 32<=x<127) or "(no name)"
    except Exception: return "?"
LO=0x40A01808
for idx in (120,127,142):
    e=LO+idx*0x20
    link=u32(e); eid=u32(e+8); m=u32(e+0x10)
    s=slot_of(link)
    print("entry %3d 0x%08X id=0x%03X maskfield=0x%X link=0x%08X slot=%s name=%s" % (
        idx,e,eid or 0,m or 0,link or 0,s, name_of(link) if s is not None else "-"))
print("")
print("persistent state of those entries:")
for idx in (120,127,142):
    e=LO+idx*0x20
    print("   %3d cond=0x%08X  link0=0x%08X link1=0x%08X" % (idx,u32(e+0x1C) or 0,u32(e) or 0,u32(e+4) or 0))
