
"""实验A：用固件自己的 LVS 初始化函数，在一个干净缓冲区上构造 LVS 对象。

这是**实验性刺激**，不是固件补丁：
  * 不改镜像、不改设备模型；
  * 只是把固件自己的初始化函数当 API 调用一次，看它是否能构造、会不会碰到未建模硬件。
"""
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
BUF=0x40D00000
STUB=0x0F000FF0
for pg in (BUF, 0x0F000000):
    try: uc.mem_read(pg,4)
    except Exception:
        try: uc.mem_map(pg,0x1000)
        except Exception as e: print("map fail %08X: %s"%(pg,e))
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
# 清空 0xD400 字节缓冲
zero=b"\x00"*0x1000
for k in range(0,0xE000,0x1000):
    try: uc.mem_write(BUF+k, zero)
    except Exception: uc.mem_map(BUF+k,0x1000); uc.mem_write(BUF+k, zero)
print("CPSR=0x%08X (T bit=%d)"%(uc.reg_read(UC_ARM_REG_CPSR), (uc.reg_read(UC_ARM_REG_CPSR)>>5)&1))
print("SP=0x%08X"%(uc.reg_read(UC_ARM_REG_SP)))
# 保留当前上下文
saved={r:uc.reg_read(r) for r in (UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0)}
n0=len(c.journal.records)
uc.reg_write(UC_ARM_REG_LR, STUB)
uc.reg_write(UC_ARM_REG_R0, BUF)      # 对象指针
uc.reg_write(UC_ARM_REG_R1, 0)
c.max_ins=0; c._stop_reason=""
err=None
try: uc.emu_start(0x02672CE0, 0, 0, 5_000_000)
except Exception as e: err=str(e)
print("")
print("调用 LVS 初始化 0x02672CE0(buf) 结果：")
print("  pc=0x%08X stop=%s err=%s ins=%d"%(uc.reg_read(UC_ARM_REG_PC),c._stop_reason or "-",err,c.ins))
print("  journal +%d"%(len(c.journal.records)-n0))
for r in c.journal.records[n0:n0+15]:
    print("     pc=0x%08X %s addr=0x%08X size=%d val=0x%08X %s %s"%(r.pc,r.kind,r.addr,r.size,r.value,r.region,r.reason))
print("")
print("对象字段（调用后）：")
for off in (0x00,0x04,0x08,0x0C,0x10,0x9758,0x9AF8,0x9B10,0xAC8C,0xACAD,0xD258):
    v=u32(BUF+off)
    print("   [+0x%04X] = 0x%08X"%(off,v if v is not None else 0))
