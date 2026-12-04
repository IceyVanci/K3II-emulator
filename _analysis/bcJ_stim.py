
"""显示请求最小刺激：直接调用固件自己的显示请求 API，观察严格模式是否报出未建模的显示控制器地址。

设计说明（不是固件补丁）：
  * 不改任何固件字节；
  * 只在 RAM 里摆上固件自己要求的前置条件（相当于"按下了某个键"的外部刺激）；
  * 然后从固件自己的入口 0x02667160 进入，让固件自己的代码决定做什么。
"""
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_LR,
                               UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S

LVS = int(sys.argv[1], 16)
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
print("LVS=0x%08X"%LVS)
print("before: [AC8C]=0x%08X byte[ACAD]=%s [9758]=0x%08X byte[D258]=%s"%(
    u32(LVS+0xAC8C) or 0, u8(LVS+0xACAD), u32(LVS+0x9758) or 0, u8(LVS+0xD258)))
# 刺激：把门①的字节标志置 1（这是唯一的"外部输入"）
if u8(LVS+0xACAD)==0:
    uc.mem_write(LVS+0xACAD, b"\x01")
    print("stimulus: byte[LVS+0xACAD] := 1")
# 造一个回程桩
STUB=0x0F000FF0
try: uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
except Exception:
    uc.mem_map(0x0F000000,0x1000); uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
before_j=len(c.journal.records)
uc.reg_write(UC_ARM_REG_LR, STUB)
uc.reg_write(UC_ARM_REG_R0, LVS)
uc.reg_write(UC_ARM_REG_R1, 0)
c._stop_reason=""
c.max_ins=0
try:
    uc.emu_start(0x02667160, 0, 0, 3_000_000)
except Exception as e:
    print("emu error: %s"%e)
pc=uc.reg_read(UC_ARM_REG_PC)
print("after call: pc=0x%08X ins=%d stop=%s"%(pc,c.ins,c._stop_reason or "-"))
print("after: byte[LVS+0xD258]=%s"%u8(LVS+0xD258))
print("journal +%d"%(len(c.journal.records)-before_j))
for r in c.journal.records[before_j:before_j+12]:
    print("   ins=%d pc=0x%08X %s addr=0x%08X size=%d value=0x%08X %s %s"%(
        r.ins,r.pc,r.kind,r.addr,r.size,r.value,r.region,r.reason))
