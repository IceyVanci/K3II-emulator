
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,
                               UC_ARM_REG_SP,UC_ARM_REG_CPSR)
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
OBJ=0x4047CC28
print("=== 显示管理器单例对象 0x%08X ==="%OBJ)
for off in range(0,0x50,4):
    v=u32(OBJ+off)
    extra=""
    if v and 0x40000000<=v<0x42000000:
        extra="  (RAM, vt=0x%08X)"%(u32(v) or 0)
    elif v and 0x02900000<=v<0x02B00000:
        extra="  (rodata)"
    print("   [+0x%02X] = 0x%08X%s"%(off,v or 0,extra))
print("")
SO1=u32(OBJ+0x1C); SO2=u32(OBJ+0x20)
for nm,so in (("[+0x1C]",SO1),("[+0x20]",SO2)):
    print("--- 子对象 %s = 0x%08X ---"%(nm,so or 0))
    if not so: continue
    for off in range(0,0x30,4):
        v=u32(so+off)
        extra=""
        if v and 0x02900000<=v<0x02B00000: extra="  (vt?)"
        print("   [+0x%02X] = 0x%08X%s"%(off,v or 0,extra))
    print("")
