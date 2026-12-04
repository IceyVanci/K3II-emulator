
"""自动供位跑完后：看帧缓冲 0x20A00000 有没有内容，并导成 PNG。"""
import sys, collections, zlib, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
TB=0x409F8008+68*0xF0
STUB=0x0F000FF0; STK=0x0F0007F0
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
uc.reg_write(UC_ARM_REG_R0,TB); uc.reg_write(UC_ARM_REG_R1,0)
o={"ok":False}
def p0(uc,address,size,user):
    if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
c.max_ins=c.ins+300_000; c._stop_reason=""
c.run(entry=0x0213F068, max_ins=c.max_ins)
uc.hook_del(h)
uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
SAT=set()
def onread(uc,access,address,size,value,user):
    if 0x20000000<=address<0x30000000 and address not in SAT:
        SAT.add(address)
        try: uc.mem_write(address,(b"\xff"*max(size,4)))
        except Exception: pass
FB=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x20A00000<=address<0x20D00000: FB[address>>12]+=1
def p(uc,address,size,user):
    if address==0x0213F3D8 and uc.reg_read(UC_ARM_REG_R0)==TB:
        uc.reg_write(UC_ARM_REG_R0,0); uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onread)
hc=uc.hook_add(unicorn.UC_HOOK_CODE,p); uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=pc0, max_ins=c.ins+40_000_000)
uc.hook_del(hc)
print("stop=%s"%st["stop_reason"])
print("帧缓冲 0x20A00000 段的写：%d 次，涉及 %d 页"%(sum(FB.values()),len(FB)))
for pg,n in FB.most_common(6):
    print("   0x%05X000  x%d"%(pg,n))
# 直接看 0x20A00000 前 64 字节
try:
    head=bytes(uc.mem_read(0x20A00000,64))
    print("0x20A00000 前 64 字节:",head.hex())
    nz=sum(1 for b in head if b)
    print("其中非零字节:",nz)
except Exception as e:
    print("读 0x20A00000 失败:",e)
