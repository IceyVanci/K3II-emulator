
import sys, struct
sys.path.insert(0,".")
from capstone import *
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
EVBASE=0x40A01808; STR=0x20
for idx in (105,108,123):
    e=EVBASE+idx*STR
    print("=== 事件条目 idx=%d @0x%08X ==="%(idx,e))
    for off in range(0,STR,4):
        print("   +0x%02X = 0x%08X"%(off,u32(e+off) or 0))
    print("")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== set_event 0x0213EBA4 ===")
for i in md.disasm(bytes(IMG[0x0213EBA4-BASE:0x0213EBA4-BASE+0x90]),0x0213EBA4):
    print("   0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
