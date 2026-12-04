
"""0x02714F54 期望的对象 = [app+0x2C]，app = 0x024F1748() 的单例。
先验证形状，再尝试合法调用。"""
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
SNAP=S.read("_checkpoints/boot.k3s")
c,_=S.restore(IMG, SNAP, mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
APP=0x40484708
print("app 单例对象 = 0x%08X"%APP)
for off in (0x00,0x1C,0x24,0x2C,0x30):
    print("   [app+0x%02X] = 0x%08X"%(off,u32(APP+off) or 0))
DISP=u32(APP+0x2C)
print("")
print("显示对象 = [app+0x2C] = 0x%08X"%(DISP or 0))
if DISP:
    for off in (0x00,0x04,0x08,0x0C,0x10,0x14,0x18,0x1C,0x20,0x24,0x28,0x2C,0x30,0x44):
        v=u32(DISP+off)
        extra=""
        if v and 0x40000000<=v<0x42000000:
            extra="  (RAM, 首字=0x%08X)"%(u32(v) or 0)
        elif v and 0x02900000<=v<0x02B00000: extra="  (rodata)"
        print("   [disp+0x%02X] = 0x%08X%s"%(off,v or 0,extra))
    print("   byte[disp+0x44] = %s"%u8(DISP+0x44))
