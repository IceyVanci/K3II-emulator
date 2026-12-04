
"""唤醒显示任务后，抓它访问的所有设备（MMIO）——这就是显示控制器的所在。"""
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
TCB66=0x409F8008+66*0xF0; DISP=0x40BBDA60
STUB=0x0F000FF0; STK=0x0F0007F0
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
def rd(a,n=4):
    try: return int.from_bytes(bytes(uc.mem_read(a,n)),"little")
    except Exception: return None
def isdev(a):
    return ((0x20000000<=a<0x21000000) or (0x30000000<=a<0x31000000) or
            (0xC0000000<=a<0xE0000000) or (0xF8000000<=a<0xFFFF0000) or
            (0xCF000000<=a<0xCF010000))
uc.mem_write(DISP+0x44, b"\x01")
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR, cpsr0|0x80)
uc.reg_write(UC_ARM_REG_LR, STUB); uc.reg_write(UC_ARM_REG_SP, STK)
uc.reg_write(UC_ARM_REG_R0, TCB66); uc.reg_write(UC_ARM_REG_R1, 0)
o={"ok":False}
def p0(uc,address,size,user):
    if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
c.max_ins=c.ins+300_000; c._stop_reason=""
c.run(entry=0x0213F068, max_ins=c.max_ins)
uc.hook_del(h)
uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
wr=collections.Counter(); rd_c=collections.Counter(); wpc={}
def onw(uc,access,address,size,value,user):
    if isdev(address):
        wr[(address>>4)<<4]+=1
        if ((address>>4)<<4) not in wpc: wpc[(address>>4)<<4]=(uc.reg_read(UC_ARM_REG_PC),value,size)
def onr(uc,access,address,size,value,user):
    if isdev(address): rd_c[(address>>4)<<4]+=1
hw=uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
hr=uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
k={0x02714F54:"start-work",0x02714F18:"arm"}
hh={x:0 for x in k}
def pc(uc,address,size,user):
    if address in hh: hh[address]+=1
hp=uc.hook_add(unicorn.UC_HOOK_CODE,pc)
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=pc0, max_ins=c.ins+20_000_000)
print("唤醒=%s 跑完 stop=%s ticks=%d"%(o["ok"],st["stop_reason"],st["timer_ticks"]))
print("start-work=%d arm=%d"%(hh[0x02714F54],hh[0x02714F18]))
print("")
print("=== 设备写（按 16 字节块汇总）===")
for a,n in wr.most_common(30):
    pcv,v,sz=wpc[a]
    print("   0x%08X  x%-6d 首次: pc=0x%08X val=0x%X size=%d"%(a,n,pcv,v or 0,sz))
print("")
print("=== 设备读 ===")
for a,n in rd_c.most_common(20):
    print("   0x%08X  x%d"%(a,n))
