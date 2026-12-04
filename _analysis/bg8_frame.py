
import sys
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def rd(a,n=4):
    try: return int.from_bytes(bytes(uc.mem_read(a,n)),"little")
    except Exception: return None
TCB=0x409F8008+66*0xF0
SP=rd(TCB+0xE0)
print("slot66 TCB=0x%08X  saved SP(TCB+0xE0)=0x%08X"%(TCB,SP or 0))
if SP:
    print("保存的寄存器帧（从 SP 起 24 字）：")
    for k in range(24):
        v=rd(SP+k*4)
        tag=""
        if v and 0x02000000<=v<0x02A00000: tag="  (代码地址)"
        elif v and 0x02700000<=v<0x02730000: tag="  <<< 显示模块"
        print("   [SP+0x%02X] = 0x%08X%s"%(k*4,v or 0,tag))
print("")
for name,off in [("+0xC8",0xC8),("+0xCC",0xCC),("+0xD8",0xD8),("+0xE0",0xE0),("+0xE4",0xE4),("+0xE8",0xE8)]:
    print("   TCB%s = 0x%08X"%(name,rd(TCB+off) or 0))
