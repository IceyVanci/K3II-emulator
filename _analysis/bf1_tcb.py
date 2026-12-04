
import sys
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
TB=0x409F8008; STR=0xF0
EVLO,EVHI=0x40A01808,0x40A03850
for slot in (66,74,68):
    a=TB+slot*STR
    print("=== 槽 %d TCB 0x%08X ==="%(slot,a))
    for off in range(0,STR,4):
        v=u32(a+off)
        tag=""
        if v and EVLO<=v<EVHI: tag="  <<< 事件表条目 (idx %d)"%((v-EVLO)//0x20)
        elif v and 0x40A00000<=v<0x40B00000: tag="  (内核区)"
        elif v and 0x40000000<=v<0x42000000: tag="  (RAM)"
        elif v and 0x02000000<=v<0x02A00000: tag="  (代码/白板)"
        print("   +0x%02X = 0x%08X%s"%(off,v or 0,tag))
    print("")
